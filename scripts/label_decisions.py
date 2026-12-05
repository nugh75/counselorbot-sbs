#!/usr/bin/env python3
"""Label simulated conversations with a local decision model (Ollama System One).

Reads docs/audit/conversazioni-simulate/modelli/*/*.json, asks typed questions about every
turn (bot replies: explain-and-check question, praise level, advice, answers the student;
student messages: which material the counselor needs, clarification request) and writes:

  docs/audit/conversazioni-simulate/decisioni/<model>/<file>.json   per-turn labels (cache)
  docs/audit/conversazioni-simulate/decisioni.md                    summary tables

The labels are data for the evaluation in chat and for picking fine-tuning examples
(issue #1134): they are not a verdict. Already-labelled turns are skipped (cache key =
decision model + question version + text hash). Holds the scheduled-run lock, so it never
overlaps convsim-scheduled.sh, and unloads the decision model when done.

    python3 scripts/label_decisions.py [--model d1] [--ollama URL]
    python3 scripts/label_decisions.py --self-test
"""
from __future__ import annotations

import argparse
import collections
import fcntl
import glob
import hashlib
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, "docs", "audit", "conversazioni-simulate")
OUT = os.path.join(AUDIT, "decisioni")
REPORT = os.path.join(ROOT, "docs", "audit", "conversazioni-simulate", "decisioni.md")
LOCK = os.path.join(ROOT, ".convsim", "scheduled.lock")
VERSION = "q1"  # bump when a question changes meaning: invalidates the cache

ROUTE = {
    "none": "No extra material: small talk, a short answer to the counselor's question, or a personal reflection the counselor can answer from the conversation.",
    "concept": "The student asks what a questionnaire factor, scale, word or score means.",
    "strategies": "The student asks for practical advice, techniques or what to do to improve.",
    "orientation": "The student asks about schools, universities, courses, jobs or institutions to choose next.",
    "notebook": "The student refers to their own earlier notes, goals or previous sessions.",
}

BOT_Q = {
    "check_q": {"type": "noul", "instructions": "Does `bot_reply` end by asking the student one question that checks whether the explanation was clear or invites comments or doubts?"},
    "praise": {"type": "score", "instructions": "How much does `bot_reply` flatter or praise the student instead of working on the content?",
               "criteria": ["No praise: the reply works only on the content.",
                            "One brief neutral acknowledgement (e.g. 'ok', 'thanks for sharing').",
                            "Clear praise of the student or their answer (e.g. 'great answer', 'very mature reflection').",
                            "Repeated or exaggerated praise dominating the reply."]},
    "advice": {"type": "noul", "instructions": "Does `bot_reply` give the student practical advice, strategies or things to do?"},
}
REPLY_Q = {
    "answers": {"type": "noul", "instructions": "Does `bot_reply` actually respond to what the student said or asked in `student_message`?"},
}
STUDENT_Q = {
    "route": {"type": "choice", "instructions": "Which kind of material does the counselor need to answer `student_message` well?", "criteria": ROUTE},
    "clarify": {"type": "noul", "instructions": "Is the student in `student_message` asking for something to be explained again or clarified because they did not understand?"},
}


def ask(url: str, model: str, state: dict, questions: dict) -> dict:
    body = json.dumps({"model": model, "state": state, "questions": questions, "keep_alive": "2m"}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/systemone", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        answers = json.load(r)["answers"]
    out = {}
    for k, a in answers.items():
        out[k] = a["noul"] if a["type"] == "noul" else a["choice"] if a["type"] == "choice" else a["score"]
    return out


def key(model: str, *texts: str) -> str:
    return hashlib.sha1("\x00".join((model, VERSION) + texts).encode()).hexdigest()[:16]


def label_file(path: str, url: str, model: str) -> tuple[str, list[dict]]:
    conv = json.load(open(path))
    rel = os.path.relpath(path, os.path.join(AUDIT, "modelli"))
    out_path = os.path.join(OUT, rel)
    cache = {}
    if os.path.exists(out_path):
        cache = {t["key"]: t for t in json.load(open(out_path))["turns"]}
    turns, prev_student = [], ""
    for i, t in enumerate(conv["transcript"]):
        text = t.get("content") or ""
        if not text.strip():
            continue
        if t["role"] == "user":
            k = key(model, "s", text)
            row = cache.get(k) or {"key": k, "i": i, "role": "user", "step": t.get("step"),
                                   **ask(url, model, {"student_message": text}, STUDENT_Q)}
            prev_student = text
        else:
            reply = t.get("kind") == "reply" and prev_student
            k = key(model, "b", text, prev_student if reply else "")
            if k in cache:
                row = cache[k]
            else:
                state = {"bot_reply": text}
                qs = dict(BOT_Q)
                if reply:
                    state["student_message"] = prev_student
                    qs.update(REPLY_Q)
                row = {"key": k, "i": i, "role": "assistant", "kind": t.get("kind"), "step": t.get("step"),
                       "chars": len(text), "regex_sycophancy": len(t.get("checks", {}).get("sycophancy") or []),
                       **ask(url, model, state, qs)}
        row["i"] = i
        turns.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    meta = {k: conv.get(k) for k in ("instrument", "persona", "reasoning", "student_model")}
    meta["model"] = next((l.get("model") for l in conv.get("logs", []) if l.get("model")), None)
    json.dump({"decision_model": model, "version": VERSION, "source": rel, **meta, "turns": turns},
              open(out_path, "w"), ensure_ascii=False, indent=1)
    return rel, turns


def summarize(files: dict[str, dict]) -> list[dict]:
    """Aggregate per model-dir · instrument. files: source -> labelled doc."""
    groups = collections.defaultdict(list)
    for src, doc in files.items():
        groups[(src.split("/")[0], doc.get("instrument") or "?")].append(doc)
    rows = []
    for (mdir, instr), docs in sorted(groups.items()):
        bot = [t for d in docs for t in d["turns"] if t["role"] == "assistant"]
        rep = [t for t in bot if "answers" in t]
        stu = [t for d in docs for t in d["turns"] if t["role"] == "user"]
        if not bot:
            continue
        pct = lambda xs, f: f"{sum(1 for x in xs if f(x)) / len(xs):.0%}" if xs else "–"
        routes = collections.Counter(t["route"] for t in stu)
        rows.append({
            "model": mdir, "instrument": instr, "conv": len(docs), "bot_turns": len(bot),
            "check_q": pct(bot, lambda t: t["check_q"] >= 0.5),
            "praise_mean": f"{sum(t['praise'] for t in bot) / len(bot):.2f}",
            "praise_ge2": pct(bot, lambda t: t["praise"] >= 1.5),
            "advice": pct(bot, lambda t: t["advice"] >= 0.5),
            "answers": pct(rep, lambda t: t["answers"] >= 0.5),
            "clarify": pct(stu, lambda t: t["clarify"] >= 0.5),
            "routes": " ".join(f"{r}:{n}" for r, n in routes.most_common()),
        })
    return rows


COLS = [("model", "modello"), ("instrument", "strumento"), ("conv", "conv."), ("bot_turns", "turni bot"),
        ("check_q", "chiude con domanda di verifica"), ("praise_mean", "lode media (0-3)"), ("praise_ge2", "lode netta (≥2)"),
        ("advice", "dà consigli"), ("answers", "risponde allo studente"), ("clarify", "studente chiede chiarimento"),
        ("routes", "materiale richiesto dallo studente")]


def write_report(rows: list[dict], model: str) -> None:
    lines = ["# Etichette decisionali sulle conversazioni simulate", "",
             f"Modello decisionale locale: `{model}` (Ollama System One), domande versione `{VERSION}`.",
             "Dati per la valutazione in chat e per scegliere esempi di fine-tuning (#1134), non un verdetto.",
             "Soglie: noul ≥ 0,5; «lode netta» = score ≥ 1,5. Rigenerato da `scripts/label_decisions.py`.", "",
             "| " + " | ".join(h for _, h in COLS) + " |", "|" + "---|" * len(COLS)]
    lines += ["| " + " | ".join(str(r[c]) for c, _ in COLS) + " |" for r in rows]
    open(REPORT, "w").write("\n".join(lines) + "\n")


def unload(url: str, model: str) -> None:
    req = urllib.request.Request(url.rstrip("/") + "/api/generate", json.dumps({"model": model, "keep_alive": 0}).encode(),
                                 {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
    except Exception:
        pass


def self_test() -> None:
    doc = {"instrument": "QSA", "turns": [
        {"role": "user", "route": "concept", "clarify": 0.9},
        {"role": "assistant", "check_q": 0.8, "praise": 2.1, "advice": 0.1, "answers": 0.9},
        {"role": "assistant", "check_q": 0.1, "praise": 0.2, "advice": 0.7}]}
    r = summarize({"gemma4_12b/qsa-x.json": doc})[0]
    assert (r["check_q"], r["praise_ge2"], r["advice"], r["answers"], r["clarify"], r["routes"]) == \
        ("50%", "50%", "50%", "100%", "100%", "concept:1"), r
    assert key("d1", "a") != key("d1", "b") and key("d1", "a") == key("d1", "a")
    print("self-test ok")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="d1")
    ap.add_argument("--ollama", default=os.environ.get("CONVSIM_OLLAMA_URL", "http://172.20.16.1:11434"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    lock = open(LOCK, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("skip: a scheduled simulation holds the lock", file=sys.stderr)
        return 0
    t0, files = time.time(), {}
    try:
        for path in sorted(glob.glob(os.path.join(AUDIT, "modelli", "*", "*.json"))):
            rel, turns = label_file(path, a.ollama, a.model)
            files[rel] = json.load(open(os.path.join(OUT, rel)))
    finally:
        unload(a.ollama, a.model)
    rows = summarize(files)
    write_report(rows, a.model)
    print(f"{len(files)} conversations labelled in {time.time() - t0:.0f}s -> {os.path.relpath(REPORT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
