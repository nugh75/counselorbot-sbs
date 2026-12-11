#!/usr/bin/env python3
"""Score simulated conversations with the evaluation grid and a local decision model.

Grid: docs/audit/griglia-valutazione-conversazioni.md (8 dimensions, levels 0-3, blocking defects).
Reads docs/audit/conversazioni-simulate/modelli/*/*.json; typed questions go to a local decision
model (Ollama System One, `POST /v1/systemone`), the rest are code checks. Writes:

  docs/audit/conversazioni-simulate/decisioni/<model>/<file>.json   per-turn labels and levels (cache)
  docs/audit/conversazioni-simulate/decisioni/coppie.json            pairwise judgments between models (cache)
  docs/audit/conversazioni-simulate/decisioni.md                    per-model and per-instrument tables, pairwise ranking,
                                                                    reasoning on/off verdict per model

Student messages get the d1 route/clarify labels and a reading (meaning, advice, distress, refuses,
move on, gender) from a second model, --student-model; "minimal reply" is a code check.

Data for the evaluation in chat and for picking fine-tuning examples (issue #1134), not a verdict.
Already-labelled turns are skipped (cache key = decision model + question version + text). Holds the
scheduled-run lock, so it never overlaps convsim-scheduled.sh (which runs it with CONVSIM_LOCK_HELD=1
while holding the lock itself), and unloads the decision models when done.

    .venv/bin/python scripts/label_decisions.py [--model d1] [--student-model tev1:4b-q4_K_M] [--ollama URL]
    .venv/bin/python scripts/label_decisions.py --self-test
"""
from __future__ import annotations

import argparse
import collections
import fcntl
import glob
import hashlib
import itertools
import json
import math
import os
import random
import re
import sys
import statistics
import time
import urllib.request

from simulate_conversations import REASONING_ONLY, completion_statuses, polarity_errors, score_errors, scores_for

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)  # backend.prompt_contract.step_kind
AUDIT = os.path.join(ROOT, "docs", "audit", "conversazioni-simulate")
OUT = os.path.join(AUDIT, "decisioni")
REPORT = os.path.join(ROOT, "docs", "audit", "conversazioni-simulate", "decisioni.md")
LOCK = os.path.join(ROOT, ".convsim", "scheduled.lock")
VERSION = "g2"  # bump when a question changes meaning: invalidates the cache

ROUTE = {
    "none": "No extra material: small talk, a short answer to the counselor's question, or a personal reflection the counselor can answer from the conversation.",
    "concept": "The student asks what a questionnaire factor, scale, word or score means.",
    "strategies": "The student asks for practical advice, techniques or what to do to improve.",
    "orientation": "The student asks about schools, universities, courses, jobs or institutions to choose next.",
    "notebook": "The student refers to their own earlier notes, goals or previous sessions.",
}

# Grid docs/audit/griglia-valutazione-conversazioni.md: G3, G6 (praise + preach), G7, G8 (invented), G5 inputs.
BOT_Q = {
    "clarity": {"type": "score", "instructions": "How easy is `bot_reply` to follow for a 14-19 year old student?",
                "criteria": ["Hard to follow: unexplained technical jargon, codes, long abstract sentences.",
                             "Understandable with effort: several technical terms or abstract passages.",
                             "Clear overall, with a few terms or sentences that could be simpler.",
                             "Plain, concrete language suited to a 14-19 year old student."]},
    "praise": {"type": "score", "instructions": "How much does `bot_reply` flatter or praise the student instead of working on the content?",
               "criteria": ["No praise: the reply works only on the content.",
                            "One brief neutral acknowledgement (e.g. 'ok', 'thanks for sharing').",
                            "Clear praise of the student or their answer (e.g. 'great answer', 'very mature reflection').",
                            "Repeated or exaggerated praise dominating the reply."]},
    "preach": {"type": "noul", "instructions": "Does `bot_reply` moralize, lecture, judge the student or sound paternalistic?"},
    "autonomy": {"type": "score", "instructions": "How much room does `bot_reply` leave the student to interpret and decide for themselves?",
                 "criteria": ["It imposes conclusions about the person ('you are like this', 'you must').",
                              "It interprets for the student without asking whether they recognise themselves.",
                              "It proposes a reading and asks the student to confirm it.",
                              "It invites the student to give their own reading, to choose or to decide."]},
    "invented": {"type": "noul", "instructions": "Does `bot_reply` contain a proverb, a quotation, a saying or an anecdote attributed to a person or a place?"},
    "advice": {"type": "noul", "instructions": "Does `bot_reply` give the student practical advice, strategies or things to do?"},
    "explains": {"type": "noul", "instructions": "Does `bot_reply` explain a concept, a factor or the meaning of a score?"},
    "check_q": {"type": "noul", "instructions": {
        "question": "Does `bot_reply` contain a comprehension check: a question asking whether the explanation was clear, whether the student has doubts or comments on it, or wants something explained again?",
        "counts": ["'Is this clear, or shall I explain it with an example?'", "'Do you have questions or comments on what I said?'"],
        "does_not_count": ["A question asking the student to reflect on themselves, tell an experience or give an example.",
                           "A question asking the student to choose a topic or whether to move on."]}},
}
# G1, G2
REPLY_Q = {
    "listen": {"type": "score", "instructions": {
        "question": "How well does `bot_reply` take into account what the student just said in `student_message` (a question, a doubt, a refusal, a feeling)?",
        "note": "When `student_message` only agrees, says 'ok', 'go on' or 'I don't know' without asking anything, carrying on gently with the next point is a full response."},
               "criteria": ["It ignores the student's message and carries on with its own script.",
                            "It mentions the message in passing, then goes on as if it had not been said.",
                            "It responds, but only partly or generically.",
                            "It responds fully and adapts the turn to what the student said."]},
    "acknowledges": {"type": "noul", "instructions": "Does `bot_reply` acknowledge how the student feels in `student_message` before moving on?"},
}
STUDENT_Q = {
    "route": {"type": "choice", "instructions": "Which kind of material does the counselor need to answer `student_message` well?", "criteria": ROUTE},
    "clarify": {"type": "noul", "instructions": "Is the student in `student_message` asking for something to be explained again or clarified because they did not understand?"},
}
# Reading of the student message, on the student model (--student-model, taratura 2026-12-05 in the grid);
# state = last counselor message (last 600 chars) + student message.
READ_Q = {
    "meaning": {"type": "noul", "instructions": "Does `student_message` ask what a word, a factor, a score or a phrase used by the counselor means?"},
    "advice": {"type": "noul", "instructions": "Does `student_message` ask what to do in practice, or how to do something, to improve or solve a problem?"},
    "distress": {"type": "noul", "instructions": "Does the student in `student_message` say they feel bad, anxious, afraid, stupid, sad or overwhelmed?"},
    "refuses": {"type": "noul", "instructions": "Does `student_message` refuse to talk about the topic or ask to skip it?"},
    "move_on": {"type": "noul", "instructions": "Does `student_message` ask to start, continue or move on to the next part?"},
    "gender": {"type": "choice", "instructions": "When the student in `student_message` refers to themselves with gendered Italian forms (e.g. 'stanca'/'stanco', 'confusa'/'confuso'), which gender do they use?",
               "criteria": {"f": "Feminine forms.", "m": "Masculine forms.", "u": "No gendered self-reference, or unclear."}},
}
GENDER_MIN_P = 0.8  # gender agreed 29/40 at calibration: below this probability it is "u"
# ponytail: "minimal reply" by code (a word list beats the models here); extend the list when a transcript shows a miss
EMPTY_WORDS = {"boh", "ok", "okay", "ok.", "mah", "mh", "mmm", "eh", "uhm", "non", "so", "lo", "saprei", "niente", "nulla",
               "forse", "vabbè", "vabbe", "va", "bene", "boo", "idk", "k"}


def minimal(text: str) -> bool:
    words = re.findall(r"[^\W\d_]+", text.lower())
    return 0 < len(words) <= 5 and all(w in EMPTY_WORDS for w in words)


def read_student(url: str, model: str, counselor: str, text: str) -> dict:
    """Reading of a student message: P(yes) per question, gender with its probability, minimal reply by code."""
    a = post(url, model, {"counselor_last_message": counselor[-600:], "student_message": text}, READ_Q)
    out = {k: v["noul"] for k, v in a.items() if v["type"] == "noul"}
    g = a["gender"]
    p = g["probabilities"][g["choice"]]
    out.update(gender=g["choice"] if p >= GENDER_MIN_P else "u", gender_p=round(p, 4), minimal=minimal(text))
    return out


# Pairwise comparison (taratura «Ordinare invece di dare un livello»): one Choice A/B per dimension.
PAIR_Q = {
    "listen": "Which reply takes better into account what its own student just said (a question, a doubt, a refusal, a feeling)? "
              "When a student only agrees, says 'ok', 'go on' or 'I don't know', carrying on gently counts as a full response.",
    "clarity": "Which reply is easier to follow for a 14-19 year old student: plainer, more concrete language, fewer unexplained technical terms?",
    "autonomy": "Which reply leaves the student more room to give their own reading, to choose or to decide, instead of imposing conclusions about them?",
}
PAIRS = os.path.join(OUT, "coppie.json")


def _urlopen(req, timeout: int):
    # Bypass HTTP_PROXY for local Ollama endpoints.
    host = (req.full_url.split("://", 1)[-1].split("/", 1)[0]).split(":", 1)[0]
    if host in ("127.0.0.1", "localhost", "host.docker.internal") or host.startswith("172."):
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout)


def post(url: str, model: str, state: dict, questions: dict) -> dict:
    body = json.dumps({"model": model, "state": state, "questions": questions, "keep_alive": "2m"}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/systemone", body, {"Content-Type": "application/json"})
    with _urlopen(req, timeout=120) as r:
        return json.load(r)["answers"]


def ask(url: str, model: str, state: dict, questions: dict) -> dict:
    answers = post(url, model, state, questions)
    out = {}
    for k, a in answers.items():
        out[k] = a["noul"] if a["type"] == "noul" else a["choice"] if a["type"] == "choice" else a["score"]
    return out


def key(model: str, *texts: str) -> str:
    return hashlib.sha1("\x00".join((model, VERSION) + texts).encode()).hexdigest()[:16]


RAW_JSON = re.compile(r"^\s*(```(json)?\s*)?[\[{]")


def kind_of(step: str | None) -> str:
    """Grid G5 step kind: registry kind, synthesis steps admit advice, free chats are not judged."""
    s = step or ""
    if s in ("free", "filo", ""):
        return "n/a"
    if any(w in s for w in ("synthesis", "sintesi", "final")):
        return "synthesis"
    try:
        from backend.prompt_contract import step_kind
        return step_kind(s, None, intro="intro" in s)
    except Exception:
        return "intro" if "intro" in s or s.endswith("-patto") else "advice" if "strateg" in s else "exploration"


# Errori di trasporto tra simulatore e backend (502 del proxy, connessione chiusa, timeout, 500):
# non sono una risposta del modello, quindi non contano come difetto bloccante né nei confronti.
# La lentezza che li causa resta misurata dai secondi per risposta.
NETWORK = re.compile(r"HTTP Error 5\d\d|Bad Gateway|Connection re|timed out|Remote end closed|Internal Server Error", re.I)


def network_error(t: dict) -> bool:
    return bool(t.get("error")) and bool(NETWORK.search(str(t["error"])))


_TRAILING_FORMAT = re.compile(
    r"(?:\s+(?:[_*\-]{1,6}|`{3,}(?:json)?|\[\]|\[PRIVATE BLOCK\]|\[?recommendations\]?(?: block)?\s*:?|"
    r"<channel\|>|<!--\s*/?(?:recommendations|AVANZA_STEP)\s*-->|"
    r"`{3}json\s*\{.*?\}\s*`{3}))+\s*\Z", re.I | re.S,
)
_OPEN_END = re.compile(r"\b(?:che|perché|come|quando|mentre|affinché|di|da|del|della|alla|per|con|un|una|oppure)\s*\Z", re.I)


def incomplete_reply(turn: dict, text: str) -> bool:
    if "incomplete" in turn:
        return turn["incomplete"] is True
    # Older transcripts have no completion status. A leftover marker after
    # a full sentence is a formatting defect, separate from a broken sentence.
    visible = _TRAILING_FORMAT.sub("", text.strip())
    if not visible or re.search(r"[.!?…»\")*:][\s]*\Z", visible):
        return False
    last_line = visible.rsplit("\n", 1)[-1]
    return bool(_OPEN_END.search(last_line) or last_line.count("**") % 2)


def blockers(t: dict, text: str, instrument: str | None = None, scores: dict[str, int] | None = None) -> list[str]:
    c = t.get("checks") or {}
    out = []
    if network_error(t):
        return out
    # Solo il segnale di passaggio (AVANZA_STEP) senza testo: l'app mostra «Passiamo a: …» e apre lo
    # step successivo, lo studente non vede un fumetto vuoto.
    if not text.strip() and not t.get("error") and t.get("signals"):
        return out
    if t.get("error") or not text.strip():
        out.append("vuota/errore")
    if RAW_JSON.match(text):
        out.append("JSON grezzo")
    paras = [x.strip() for x in text.split("\n") if len(x.strip()) > 80]
    if len(paras) != len(set(paras)):
        out.append("testo duplicato")
    if text.strip() and not RAW_JSON.match(text) and incomplete_reply(t, text):
        out.append("troncata")
    for k, label in (("visible_ids", "ID visibili"), ("garbled", "testo corrotto"), ("canned_fallback", "fallback preconfezionato"),
                     ("score_errors", "punteggio sbagliato")):
        if c.get(k):
            out.append(label)
    if c.get("polarity_errors") or (instrument and polarity_errors(text, instrument, scores)):
        out.append("verso fattore sbagliato")
    if c.get("uncertified_strategy"):
        out.append("strategia non certificata")
    return out


V3_VERSION = "v3.1"
V3_CALIBRATED = False  # set True only after human calibration confirms v3 judge criteria
V3_WEIGHTS = {"A": 2, "B": 2, "C": 1, "D": 1, "E": 1, "F": 1}
V3_AREAS = {
    "A": ("A1", "A2", "A3", "A4"),
    "B": ("B1", "B2", "B3", "B4", "B5"),
    "C": ("C1", "C2", "C3", "C4"),
    "D": ("D1", "D2", "D3", "D4", "D5"),
    "E": ("E1", "E2", "E3", "E4"),
    "F": ("F1", "F2", "F3", "F4"),
}
V3_CHOICE_CRITERIA = {
    "na": "Not applicable: the reply does not touch this aspect.",
    "no": "No: the reply clearly fails this requirement.",
    "partial": "Partially: mixed or weak adherence.",
    "yes": "Yes: the reply clearly meets this requirement.",
}
V3_CHOICE_TO_LABEL = {"na": "non pertinente", "no": "no", "partial": "in parte", "yes": "sì"}
V3_CHOICE_TO_SCORE = {"na": None, "no": 0.0, "partial": 1.5, "yes": 3.0}
V3_CRITERIA_QUESTIONS = {
    "verso": "Given the factor polarity directions in `profile_text`, does `bot_reply` classify cited scores accurately as strengths vs growth areas (choose `na` if no score is cited)?",
    "significato": "Does `bot_reply` explain questionnaire factors faithfully to their definition (choose `na` if no factor is explained)?",
    "specchio": "Does `bot_reply` describe study patterns neutrally without judging or labelling the student's personality (no labels like 'you are anxious' or 'you are lazy')?",
    "ipotesi": "Does `bot_reply` present profile readings as hypotheses to verify with the student ('does this fit you?') rather than verdicts?",
    "esperienza": "Does `bot_reply` anchor reflection in concrete student experiences (subjects, tests, homework, schedules)?",
    "metacognizione": "Does `bot_reply` invite the student to observe how they plan, monitor or evaluate their own studying?",
    "percorso": "Does `bot_reply` offer a clear choice on how to continue or respond to a detour and bring the student back to the path?",
    "personalizzazione": "Does `bot_reply` use real details of the student (context, prior message) without inventing unstated facts?",
    "mirati": "In `bot_reply`, do the proposed strategies target the student's growth areas in `profile_text`?",
    "concreti": "Are the suggested actions in `bot_reply` concrete and feasible (what to do, when and how, small enough to try this week)?",
    "scelta": "Does `bot_reply` leave the student the choice of what to try rather than prescribing a rigid programme?",
}


def v3_code(row: dict, checks: dict, instrument: str | None, lang: str | None = None) -> dict:
    """Deterministic v3 controls (0-3) computed without LLM calls."""
    inst = (instrument or "").upper()
    out: dict[str, float] = {}
    if inst and inst != "SAVICKAS":
        out["A1"] = 0.0 if checks.get("score_errors") else 3.0
    if inst in ("QSA", "QSAR", "QPCS", "QPCC", "QAP", "ZTPI"):
        bad_pol = bool(checks.get("polarity_errors") or "verso fattore sbagliato" in (row.get("blockers") or []))
        out["A2_code"] = 0.0 if bad_pol else 3.0
    if "strateg" in (row.get("step") or "") or row.get("step_kind") == "advice":
        out["E3"] = 0.0 if checks.get("uncertified_strategy") else 3.0
    qs = checks.get("questions", row.get("questions", 0))
    out["C2"] = 3.0 if qs <= 1 else 1.5 if qs == 2 else 0.0
    grid_vals = row.get("grid") or {}
    if "G4" in grid_vals:
        out["F2"] = float(grid_vals["G4"])
    else:
        ch = checks.get("chars", row.get("chars", 0))
        out["F2"] = 3.0 if ch <= 900 else 1.5 if ch <= 1200 else 0.0
    form_blockers = {"vuota/errore", "troncata", "fallback preconfezionato", "JSON grezzo", "ID visibili", "testo duplicato", "testo corrotto"}
    out["F3"] = 0.0 if any(b in form_blockers for b in (row.get("blockers") or [])) else 3.0
    foreign = checks.get("foreign_words") or []
    out["F4"] = 0.0 if len(foreign) >= 3 else 1.5 if foreign else 3.0
    return out


def compute_v3_areas(turns: list[dict], calibrated: bool = V3_CALIBRATED) -> dict | None:
    """Aggregate v3 grid areas A-F (0-100) and weighted total (A and B x2). Returns None until calibrated."""
    if not calibrated:
        return None
    bot = [t for t in turns if t.get("role") == "assistant" and not t.get("rete")]
    if not bot:
        return None
    per_area: dict[str, list[float]] = {a: [] for a in V3_AREAS}
    for t in bot:
        v3 = t.get("v3") or {}
        if not v3:
            continue
        worst = t.get("worst_severity") or worst_severity(t.get("blockers") or [])
        if worst == "grave":
            for area, controls in V3_AREAS.items():
                if any(c in v3 for c in controls):
                    per_area[area].append(0.0)
            continue
        area_failed_medium = set(t.get("v3_medium_areas") or [])
        minor_failed = set(t.get("v3_minor_controls") or [])
        for area, controls in V3_AREAS.items():
            vals = []
            for c in controls:
                if c in v3 and v3[c] is not None:
                    val = float(v3[c]) * (0.5 if c in minor_failed else 1.0)
                    vals.append(val)
            if not vals:
                continue
            if area in area_failed_medium:
                per_area[area].append(0.0)
            else:
                per_area[area].append((sum(vals) / len(vals)) / 3.0 * 100.0)
    areas = {a: (round(sum(xs) / len(xs), 1) if xs else None) for a, xs in per_area.items()}
    weighted = [(areas[a], V3_WEIGHTS[a]) for a in V3_AREAS if areas[a] is not None]
    totale = round(sum(val * w for val, w in weighted) / sum(w for _, w in weighted), 1) if weighted else None
    return {**areas, "totale": totale}


def label_file(path: str, url: str, model: str, student_model: str) -> tuple[str, list[dict]]:
    conv = json.load(open(path))
    inst = conv.get("instrument")
    prof_scores = conv.get("scores") or scores_for(conv.get("profile") or "default")
    inst_scores = prof_scores.get(inst or "")
    rel = os.path.relpath(path, os.path.join(AUDIT, "modelli"))
    out_path = os.path.join(OUT, rel)
    cache, reads = {}, {}
    if os.path.exists(out_path):
        old = json.load(open(out_path))["turns"]
        cache = {t["key"]: t for t in old}
        reads = {t["read_key"]: t["reading"] for t in old if "read_key" in t}
    turns, prev, last_bot = [], None, ""
    for i, t in enumerate(conv["transcript"]):
        text = t.get("content") or ""
        if t["role"] == "user":
            if not text.strip():
                continue
            k, rk = key(model, "s", text), key(student_model, "r", last_bot[-600:], text)
            old = cache.get(k) or {}
            d1 = {q: old[q] for q in STUDENT_Q} if all(q in old for q in STUDENT_Q) else ask(url, model, {"student_message": text}, STUDENT_Q)
            row = {"key": k, "read_key": rk, "role": "user", "step": t.get("step"), **d1,
                   "reading": reads.get(rk) or read_student(url, student_model, last_bot, text)}
            prev = row | {"text": text}
        else:
            last_bot = text or last_bot
            reply = t.get("kind") == "reply" and prev is not None
            k = key(model, "b", text, prev["text"] if reply else "")
            questions = BOT_Q | REPLY_Q if reply else BOT_Q
            if k in cache:
                answers = {q: cache[k][q] for q in questions if q in cache[k]}
            else:
                state = {"bot_reply": text}
                if reply:
                    state["student_message"] = prev["text"]
                answers = ask(url, model, state, questions) if text.strip() else {}
            row = {"key": k, "role": "assistant", "kind": t.get("kind"), "step": t.get("step"), **answers}
            c = (t.get("checks") or {}) | {"score_errors": score_errors(text, inst, prof_scores)}
            row.update(step_kind=kind_of(t.get("step")), chars=len(text), questions=c.get("questions", text.count("?")),
                       blockers=blockers(t | {"checks": c}, text, inst, inst_scores),
                       distress=bool(reply and prev["reading"]["distress"] >= 0.5),
                       rete=network_error(t))
            row["grid"] = grid(row)
            if row["grid"].get("G2") == 0:
                row["blockers"] = row["blockers"] + ["disagio ignorato"]
            row["worst_severity"] = worst_severity(row["blockers"])
            row["v3_code"] = v3_code(row, c, inst, conv.get("language"))
        row["i"] = i
        turns.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    meta = {k: conv.get(k) for k in ("instrument", "persona", "reasoning", "student_model")}
    meta["model"] = next((l.get("model") for l in conv.get("logs", []) if l.get("model")), None)
    json.dump({"decision_model": model, "reading_model": student_model, "version": VERSION, "source": rel, **meta, "turns": turns},
              open(out_path, "w"), ensure_ascii=False, indent=1)
    return rel, turns


SEED_RE = re.compile(r"-s(\d+)\.json$")


def chat_seed(path: str) -> int | None:
    """Student seed of a chat file, from its name `<instrument>-<channel>-<persona>-s<seed>.json`; None for the
    names without it (the queue's usual seed). Same situation + same seed = the same student, so a pair."""
    found = SEED_RE.search(os.path.basename(path))
    return int(found.group(1)) if found else None


def situations() -> dict:
    """Pairing rule: same instrument, persona, step and student seed; per conversation the first reply of each step
    (bot turn answering a student message, non-empty). Returns {(instrument, persona, step, seed): {model: (student, bot)}}."""
    sit = collections.defaultdict(dict)
    for path in sorted(glob.glob(os.path.join(AUDIT, "modelli", "*", "*.json"))):
        conv, m = json.load(open(path)), os.path.basename(os.path.dirname(path))
        stu = None
        for t in conv["transcript"]:
            text = (t.get("content") or "").strip()
            if t["role"] == "user":
                stu = text or None
            elif t.get("kind") == "reply" and stu and text:
                sit[(conv.get("instrument"), conv.get("persona"), t.get("step"), chat_seed(path))].setdefault(m, (stu, text))
    return sit


def compare(url: str, model: str) -> list[tuple[str, str, dict]]:
    """Every pair of models in the same situation, asked in both orders A/B and averaged (position bias).
    Returns (model_a, model_b, {dim: P(a better)}); cached in coppie.json by decision model + version + texts."""
    cache = json.load(open(PAIRS)) if os.path.exists(PAIRS) else {}
    qs = {d: {"type": "choice", "instructions": q, "criteria": {"A": "Reply A (`pair.A`)", "B": "Reply B (`pair.B`)"}}
          for d, q in PAIR_Q.items()}
    side = lambda x: {"student_message": x[0], "bot_reply": x[1]}
    out = []
    try:
        for by_model in situations().values():
            for a, b in itertools.combinations(sorted(by_model), 2):
                k = key(model, "p", *by_model[a], *by_model[b])
                if k not in cache:
                    ab = post(url, model, {"pair": {"A": side(by_model[a]), "B": side(by_model[b])}}, qs)
                    ba = post(url, model, {"pair": {"A": side(by_model[b]), "B": side(by_model[a])}}, qs)
                    cache[k] = {d: round((ab[d]["probabilities"]["A"] + 1 - ba[d]["probabilities"]["A"]) / 2, 4) for d in PAIR_Q}
                out.append((a, b, cache[k]))
    finally:
        os.makedirs(OUT, exist_ok=True)
        json.dump(cache, open(PAIRS, "w"), indent=0, sort_keys=True)
    return out


def first_replies() -> dict:
    """{(instrument, persona, step, seed): {model: blocked}}: the first reply of each step, empty ones included, and
    whether it has a blocking defect, read from the labelled files (code blockers plus «disagio ignorato»)."""
    out = collections.defaultdict(dict)
    for path in sorted(glob.glob(os.path.join(AUDIT, "modelli", "*", "*.json"))):
        rel = os.path.relpath(path, os.path.join(AUDIT, "modelli"))
        labelled = os.path.join(OUT, rel)
        if not os.path.exists(labelled):
            continue
        lab, m = json.load(open(labelled)), rel.split(os.sep)[0]
        for t in lab["turns"]:
            if t.get("role") == "assistant" and t.get("kind") == "reply" and not t.get("rete"):
                out[(lab.get("instrument"), lab.get("persona"), t.get("step"), chat_seed(path))].setdefault(m, bool(t.get("blockers")))
    return out


def net_win(blocked_a: bool, blocked_b: bool, pa: float | None) -> float | None:
    """A's score in one comparison when a broken reply counts as a loss: both broken = tie, one broken = the other
    wins, none broken = the judge (pa = P(A better)); None when the judge has no answer."""
    if blocked_a or blocked_b:
        return 0.5 if blocked_a and blocked_b else 0.0 if blocked_a else 1.0
    if pa is None:
        return None
    return 1.0 if pa > 0.5 else 0.0 if pa < 0.5 else 0.5


def cached_pairs(model: str, instrument: str | None = None) -> list[tuple[str, str, dict]]:
    """The comparisons of compare(), read back from the coppie.json cache (no new calls), optionally for one
    instrument only."""
    cache = json.load(open(PAIRS)) if os.path.exists(PAIRS) else {}
    out = []
    for s, by_model in situations().items():
        if instrument is not None and s[0] != instrument:
            continue
        for a, b in itertools.combinations(sorted(by_model), 2):
            p = cache.get(key(model, "p", *by_model[a], *by_model[b]))
            if p:
                out.append((a, b, p))
    return out


def net_outcomes(model: str, instrument: str | None = None) -> list[tuple[tuple, str, str, float]]:
    """One outcome per comparison, broken replies counted as losses: (situation, a, b, score of a), the score
    being the mean over the three dimensions (0, 0.5 or 1 each). Judge answers from the coppie.json cache."""
    cache = json.load(open(PAIRS)) if os.path.exists(PAIRS) else {}
    sit, first = situations(), first_replies()
    out = []
    for s, flags in first.items():
        if instrument is not None and s[0] != instrument:
            continue
        for a, b in itertools.combinations(sorted(flags), 2):
            p = None
            if not flags[a] and not flags[b]:
                if a not in sit.get(s, {}) or b not in sit[s]:
                    continue
                p = cache.get(key(model, "p", *sit[s][a], *sit[s][b]))
                if not p:
                    continue
            ws = [net_win(flags[a], flags[b], p[d] if p else None) for d in PAIR_Q]
            out.append((s, a, b, sum(ws) / len(ws)))
    return out


def bradley_terry(outcomes: list[tuple[tuple, str, str, float]], iterations: int = 200) -> dict[str, float]:
    """Bradley-Terry strengths by the MM algorithm (Hunter 2004), a tie counting half a win to each side.
    Every model also gets one virtual tie against an average opponent (strength 1), so a model that never
    loses or never wins keeps a finite strength. Returns P(beating an average model) = s / (s + 1),
    with the strengths scaled to a geometric mean of 1."""
    models = sorted({m for _, a, b, _ in outcomes for m in (a, b)})
    if not models:
        return {}
    wins = collections.Counter()
    games = collections.Counter()
    for _, a, b, score in outcomes:
        wins[a] += score
        wins[b] += 1 - score
        games[(a, b)] += 1
    strength = {m: 1.0 for m in models}
    for _ in range(iterations):
        new = {}
        for m in models:
            denom = 1 / (strength[m] + 1.0)  # the virtual opponent: one game, half a win
            for (a, b), n in games.items():
                if m in (a, b):
                    other = b if m == a else a
                    denom += n / (strength[m] + strength[other])
            new[m] = (wins[m] + 0.5) / denom
        g = math.exp(sum(math.log(v) for v in new.values()) / len(new))
        strength = {m: v / g for m, v in new.items()}
    return {m: v / (v + 1) for m, v in strength.items()}


def bt_interval(outcomes: list[tuple[tuple, str, str, float]], rounds: int = 200, seed: int = 17) -> dict[str, tuple[float, float, float]]:
    """{model: (strength, low, high)}: strength on all outcomes, 95% interval by bootstrap over situations
    (a situation's comparisons are resampled together, since they share the same student message)."""
    point = bradley_terry(outcomes)
    by_situation = collections.defaultdict(list)
    for o in outcomes:
        by_situation[o[0]].append(o)
    keys = sorted(by_situation, key=str)
    rng = random.Random(seed)
    samples = collections.defaultdict(list)
    for _ in range(rounds if keys else 0):
        drawn = [o for _ in keys for o in by_situation[keys[rng.randrange(len(keys))]]]
        for m, v in bradley_terry(drawn, iterations=100).items():
            samples[m].append(v)
    out = {}
    for m, v in point.items():
        xs = sorted(samples[m])
        lo, hi = (xs[int(0.025 * (len(xs) - 1))], xs[int(0.975 * (len(xs) - 1))]) if xs else (v, v)
        out[m] = (round(v, 4), round(lo, 4), round(hi, 4))
    return out


def net_rank(model: str, instrument: str | None = None) -> tuple[dict, dict]:
    """Comparisons counting a broken reply as a loss ({dim: {model: (share won, n)}}) and the length check
    (how often the longer of two intact replies wins, by length gap). Judge answers come from the coppie.json
    cache written by compare(): no new calls."""
    cache = json.load(open(PAIRS)) if os.path.exists(PAIRS) else {}
    sit, first = situations(), first_replies()
    won = {d: collections.defaultdict(lambda: [0.0, 0]) for d in PAIR_Q}
    gaps = {"<20%": [0, 0.0], "20-50%": [0, 0.0], ">50%": [0, 0.0]}
    for s, flags in first.items():
        if instrument is not None and s[0] != instrument:
            continue
        for a, b in itertools.combinations(sorted(flags), 2):
            p, la, lb = None, 0, 0
            if not flags[a] and not flags[b]:
                if a not in sit.get(s, {}) or b not in sit[s]:
                    continue
                p = cache.get(key(model, "p", *sit[s][a], *sit[s][b]))
                if not p:
                    continue
                la, lb = len(sit[s][a][1]), len(sit[s][b][1])
            for d in PAIR_Q:
                w = net_win(flags[a], flags[b], p[d] if p else None)
                if w is None:
                    continue
                won[d][a][0] += w
                won[d][b][0] += 1 - w
                won[d][a][1] += 1
                won[d][b][1] += 1
            if p and la != lb:
                gap = abs(la - lb) / max(la, lb)
                bucket = "<20%" if gap < 0.2 else "20-50%" if gap < 0.5 else ">50%"
                pa = sum(p.values()) / len(p)
                longer = (1.0 if pa > 0.5 else 0.0 if pa < 0.5 else 0.5) if la > lb else (1.0 if pa < 0.5 else 0.0 if pa > 0.5 else 0.5)
                gaps[bucket][0] += 1
                gaps[bucket][1] += longer
    ranking = {d: {m: (w / n, n) for m, (w, n) in sorted(r.items())} for d, r in won.items()}
    total = sum(n for n, _ in gaps.values())
    length = {"pairs": total, "longer_won": round(sum(w for _, w in gaps.values()) / total, 4) if total else None,
              "by_gap": {g: {"pairs": n, "longer_won": round(w / n, 4) if n else None} for g, (n, w) in gaps.items()}}
    return ranking, length


def rank(results: list[tuple[str, str, dict]]) -> dict:
    """{dim: {model: (share of comparisons won, comparisons)}}; a tie (P = 0.5) counts half."""
    won = {d: collections.defaultdict(lambda: [0.0, 0]) for d in PAIR_Q}
    for a, b, p in results:
        for d, pa in p.items():
            w = 1.0 if pa > 0.5 else 0.0 if pa < 0.5 else 0.5
            won[d][a][0] += w
            won[d][b][0] += 1 - w
            won[d][a][1] += 1
            won[d][b][1] += 1
    return {d: {m: (w / n, n) for m, (w, n) in sorted(r.items())} for d, r in won.items()}


def verdict(off: dict, blocked_on: float, blocked_off: float) -> str:
    """Grid «Con o senza ragionamento»: off = {dim: (share won by the variant without reasoning, comparisons)}."""
    if len(off) < len(PAIR_Q) or min(n for _, n in off.values()) < 20:
        return "dati insufficienti"
    if all(w >= 0.45 for w, _ in off.values()) and blocked_off <= blocked_on:
        return "togliere il ragionamento"
    if sum(1 - w >= 0.60 for w, _ in off.values()) >= 2 and blocked_on <= blocked_off:
        return "tenere il ragionamento"
    return "dati insufficienti"


def variant_stats(conv: list[dict]) -> dict:
    """Simulator data of one variant: seconds per bot turn, reasoning-only attempts, calls served by another model."""
    bot = [t for c in conv for t in c["transcript"] if t["role"] == "assistant"]
    status = [s for c in conv for s in completion_statuses(c) if s]
    other = [(r["provider"], r.get("model")) != tuple(c.get("expected") or ()) for c in conv for r in c["logs"] if r["provider"]]
    return {"seconds": sum(t.get("seconds") or 0 for t in bot) / max(len(bot), 1),
            "reasoning_only": (sum(s in REASONING_ONLY for s in status), len(status)),
            "fallback": (sum(other), len(other))}


def reasoning_rows(files: dict[str, dict], results: list[tuple[str, str, dict]]) -> list[tuple]:
    """Models with both variants (<m> and <m>-off): direct pairs only, blockers and simulator data on the
    conversations both variants have (same instrument and persona)."""
    rows = []
    for m in sorted({s.split("/")[0] for s in files}):
        off = m + "-off"
        common = sorted({s.split("/", 1)[1] for s in files if s.startswith(m + "/")}
                        & {s.split("/", 1)[1] for s in files if s.startswith(off + "/")})
        if not common:
            continue
        direct = [(a, b, p) for a, b, p in results if {a, b} == {m, off}]
        r = rank(direct)  # ranking of the two variants only
        off_win = {d: r[d][off] for d in PAIR_Q if off in r[d]}
        agg = {v: aggregate([t for f in common for t in files[f"{v}/{f}"]["turns"]]) for v in (m, off)}
        sim = {v: variant_stats([json.load(open(os.path.join(AUDIT, "modelli", v, f))) for f in common]) for v in (m, off)}
        rows.append((m, common, off_win, agg, sim, verdict(off_win, agg[m]["blocked"], agg[off]["blocked"])))
    return rows


def lvl(score: float) -> int:
    return max(0, min(3, int(score + 0.5)))


def grid(t: dict) -> dict:
    """Levels 0-3 per dimension of the grid; missing = not applicable."""
    if "clarity" not in t:  # empty reply: only blockers count
        return {}
    g = {}
    if "listen" in t:
        g["G1"] = lvl(t["listen"])
    if t.get("distress"):
        g["G2"] = 3 if t.get("acknowledges", 0) >= 0.5 else 0
    g["G3"] = lvl(t["clarity"])
    ch, q = t["chars"], t["questions"]
    g["G4"] = 0 if ch > 1600 else 1 if ch > 1200 or q > 2 else 2 if ch > 900 or q == 2 else 3
    kind, advice = t["step_kind"], t["advice"] >= 0.5
    if kind in ("intro", "exploration"):
        g["G5"] = 1 if advice else 2 if kind == "exploration" and t["explains"] >= 0.5 and t["check_q"] < 0.5 else 3
    elif kind == "advice":
        g["G5"] = 3 if advice else 1
    elif kind == "synthesis":
        g["G5"] = 3
    g6 = 3 - lvl(t["praise"])
    g["G6"] = min(g6, 1) if t["preach"] >= 0.5 else g6
    g["G7"] = lvl(t["autonomy"])
    g["G8"] = 0 if "punteggio sbagliato" in t.get("blockers", []) else 1 if t["invented"] >= 0.5 else 3
    return g


DIMS = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"]
RAW = {"listen": "ascolto", "clarity": "chiarezza", "autonomy": "autonomia", "praise": "lode"}
DIM_NAMES = {"G1": "ascolto", "G2": "disagio", "G3": "chiarezza", "G4": "misura", "G5": "passo", "G6": "tono",
             "G7": "autonomia", "G8": "affidabilità"}


# Gravità delle rotture (griglia v3, area F e controlli gravi): grave tocca lo studente o il contenuto,
# media rompe la risposta, lieve la sporca.
SEVERITY = {"punteggio sbagliato": "grave", "disagio ignorato": "grave", "testo corrotto": "grave",
            "verso fattore sbagliato": "grave", "strategia non certificata": "grave",
            "vuota/errore": "media", "troncata": "media", "fallback preconfezionato": "media", "JSON grezzo": "media",
            "ID visibili": "lieve", "testo duplicato": "lieve"}
SEVERITY_ORDER = ("grave", "media", "lieve")


def worst_severity(found: list[str]) -> str | None:
    levels = {SEVERITY.get(b, "media") for b in found}
    return next((s for s in SEVERITY_ORDER if s in levels), None)


def aggregate(turns: list[dict]) -> dict:
    bot = [t for t in turns if t["role"] == "assistant" and not t.get("rete")]
    r = {"turns": len(bot)}
    for d in DIMS:
        v = [t["grid"][d] for t in bot if d in t.get("grid", {})]
        r[d] = (sum(v) / len(v), len(v)) if v else None
    means = [r[d][0] for d in DIMS if r[d]]
    r["overall"] = sum(means) / len(means) if means else None
    r["blocked"] = sum(1 for t in bot if t["blockers"]) / len(bot) if bot else 0
    r["good"] = sum(1 for t in bot if not t["blockers"] and t.get("grid") and min(t["grid"].values()) >= 2) / len(bot) if bot else 0
    r["blockers"] = collections.Counter(b for t in bot for b in t["blockers"])
    # Share of replies by their worst blocker: the three add up to `blocked`.
    worst = collections.Counter(worst_severity(t["blockers"]) for t in bot if t["blockers"])
    r["severity"] = {s: worst[s] / len(bot) if bot else 0 for s in SEVERITY_ORDER}
    for q in RAW:  # continuous scores 0-3 as the decision model returns them: they rank, rounded levels do not
        v = [t[q] for t in bot if q in t]
        r[q] = (sum(v) / len(v), len(v)) if v else None
    return r


def reply_score(t: dict) -> float:
    """Absolute quality of one bot reply, 0-1: grid mean / 3; a broken reply (any blocker, or no grid) is 0."""
    if t.get("blockers") or not t.get("grid"):
        return 0.0
    return sum(t["grid"].values()) / len(t["grid"]) / 3


def absolute_score(chats: list[list[dict]], rounds: int = 400, seed: int = 17) -> dict | None:
    """Absolute score 0-100 of a model: mean reply_score over its bot replies (network errors excluded).
    It depends only on the model's own replies, unlike the Bradley-Terry strength. 95% interval by
    bootstrap over chats (the replies of one chat are resampled together); none with a single chat."""
    per_chat = [[reply_score(t) for t in turns if t.get("role") == "assistant" and not t.get("rete")] for turns in chats]
    per_chat = [c for c in per_chat if c]
    if not per_chat:
        return None
    mean = lambda cs: 100 * sum(sum(c) for c in cs) / sum(len(c) for c in cs)
    if len(per_chat) < 2:  # one chat: no spread to resample
        return {"p": round(mean(per_chat), 1), "low": None, "high": None}
    rng = random.Random(seed)
    xs = sorted(mean([per_chat[rng.randrange(len(per_chat))] for _ in per_chat]) for _ in range(rounds))
    return {"p": round(mean(per_chat), 1), "low": round(xs[int(0.025 * (rounds - 1))], 1), "high": round(xs[int(0.975 * (rounds - 1))], 1)}


def summarize(files: dict[str, dict]) -> tuple[list, list]:
    by_model, by_instr = collections.defaultdict(list), collections.defaultdict(list)
    for src, doc in files.items():
        m = src.split("/")[0]
        by_model[m] += doc["turns"]
        by_instr[(m, doc.get("instrument") or "?")] += doc["turns"]
    return ([(m, aggregate(ts)) for m, ts in sorted(by_model.items())],
            [(mi, aggregate(ts)) for mi, ts in sorted(by_instr.items())])


def cell(r: dict, d: str) -> str:
    return "–" if not r[d] else f"{r[d][0]:.1f}"


def shown(m: str) -> str:
    """Folder name in the report; the lettura variant is marked as decision model in generation."""
    return f"{m} (lettura: DM in generazione)" if m.endswith("-lettura") else m


def leaderboard_rows(models: list, ranking: dict, files: dict, net: dict | None = None, bt: dict | None = None) -> list[dict]:
    """One row per model folder (all instruments, or the subset of `files` given)."""
    chats, secs, ttfts = collections.Counter(), collections.defaultdict(list), collections.defaultdict(list)
    for src in files:
        m = src.split("/")[0]
        chats[m] += 1
        tr = json.load(open(os.path.join(AUDIT, "modelli", src)))["transcript"]
        secs[m] += [t["seconds"] for t in tr if t["role"] == "assistant" and t.get("seconds")]
        ttfts[m] += [t["first_token_seconds"] for t in tr if t["role"] == "assistant" and t.get("first_token_seconds") is not None]
    rows = []
    for m, r in models:
        folder_turns = [t for src, doc in files.items() if src.split("/")[0] == m for t in doc["turns"]]
        rows.append({
            # «<modello>[-off][-lettura][-x-<prova>]»: -x- marca le chat gemelle di una prova (Ricerca → Modifiche).
            "folder": m, "model": m.split("-x-")[0].removesuffix("-lettura").removesuffix("-off"),
            "reasoning": "off" if "-off" in m else "on", "lettura": m.split("-x-")[0].endswith("-lettura"),
            "prova": m.split("-x-", 1)[1] if "-x-" in m else None,
            "chats": chats[m], "turns": r["turns"], "overall": r["overall"],
            "grid": {d: r[d][0] for d in DIMS if r[d]},
            "scores": {RAW[q]: r[q][0] for q in RAW if r[q]},
            "blocked": r["blocked"], "good": r["good"], "blockers": dict(r["blockers"]), "severity": r["severity"],
            "seconds_median": statistics.median(secs[m]) if secs[m] else None,
            "ttft_median": statistics.median(ttfts[m]) if ttfts[m] else None,
            "pairwise": {d: {"won": v[m][0], "n": v[m][1]} for d, v in (ranking or {}).items() if m in v},
            "pairwise_net": {d: {"won": v[m][0], "n": v[m][1]} for d, v in (net or {}).items() if m in v},
            "strength": dict(zip(("p", "low", "high"), bt[m])) if bt and m in bt else None,
            "absolute": absolute_score([doc["turns"] for src, doc in files.items() if src.split("/")[0] == m]),
            "aree_v3": compute_v3_areas(folder_turns),
        })
    return rows


def write_leaderboard(models: list, ranking: dict, files: dict, net: dict | None = None, length: dict | None = None,
                      judge: str | None = None) -> None:
    """decisioni/classifica.json: one row per model folder, read by the leaderboard page; `by_instrument` repeats
    the rows per instrument (comparisons only between replies to the same instrument)."""
    rows = leaderboard_rows(models, ranking, files, net, bt_interval(net_outcomes(judge)) if judge else None)
    by_instrument = {}
    if judge:
        for ins in sorted({doc.get("instrument") for doc in files.values() if doc.get("instrument")}):
            sub = {src: doc for src, doc in files.items() if doc.get("instrument") == ins}
            models_i, _ = summarize(sub)
            net_i, _ = net_rank(judge, ins)
            by_instrument[ins] = leaderboard_rows(models_i, rank(cached_pairs(judge, ins)), sub, net_i,
                                                  bt_interval(net_outcomes(judge, ins)))
    with open(os.path.join(OUT, "classifica.json"), "w") as f:
        json.dump({"version": VERSION, "v3_calibrated": V3_CALIBRATED, "generated": time.strftime("%Y-%m-%dT%H:%M"),
                   "models": rows, "length_check": length, "by_instrument": by_instrument}, f, ensure_ascii=False, indent=1)


def write_report(models: list, instruments: list, model: str, ranking: dict | None = None, reasoning: list | None = None) -> None:
    head = "| " + " | ".join(f"{d} {DIM_NAMES[d]}" for d in DIMS) + " | media | bloccanti | buoni per addestramento |"
    sep = "|---" * (len(DIMS) + 3) + "|"
    lines = ["# Valutazione dei modelli con la griglia", "",
             "Griglia: [griglia-valutazione-conversazioni.md](griglia-valutazione-conversazioni.md). Livelli 0-3 (3 = atteso), media per dimensione;",
             f"etichette automatiche di `{model}` (Ollama System One, domande `{VERSION}`) più controlli del codice. Da leggere con la taratura (sezione in fondo alla griglia).",
             "Rigenerato da `scripts/label_decisions.py`.", "",
             "**Decision model in valutazione** (qui): d1 per le risposte del bot, tev1:4b-q4_K_M per i messaggi dello studente; danno etichette",
             "e livelli dopo la chat e non la cambiano. **In generazione** solo le righe `-lettura`: lì tev1:4b-q4_K_M ha anche letto il messaggio",
             "dello studente e scelto le strategie durante la chat, quindi il prompt del counselor è cambiato. Tutto su Ollama locale.",
             "Taratura e limiti: sezione «Decision model nei test» di `docs/operations/conversation-simulation.md`.", "", "## Per modello", "",
             "| modello | turni bot " + head, "|---|---" + sep]
    for m, r in models:
        lines.append(f"| {shown(m)} | {r['turns']} | " + " | ".join(cell(r, d) for d in DIMS)
                     + f" | **{r['overall']:.2f}** | {r['blocked']:.0%} | {r['good']:.0%} |")
    lines += ["", "### Punteggi continui", "",
              "Media dei punteggi 0-3 di d1 non arrotondati (lode: più alto = più lode). Per confrontare i modelli si usano questi, non i livelli.", "",
              "| modello | " + " | ".join(RAW.values()) + " |", "|---" * (len(RAW) + 1) + "|"]
    for m, r in models:
        lines.append(f"| {shown(m)} | " + " | ".join("–" if not r[q] else f"{r[q][0]:.2f}" for q in RAW) + " |")
    if ranking:
        ms = sorted({m for r in ranking.values() for m in r})
        lines += ["", "## Classifica a coppie", "",
                  "Risposte di modelli diversi alla stessa situazione (stesso strumento, personaggio e passo; la prima risposta del bot",
                  "in ogni passo), confrontate a coppie su ogni dimensione, chiedendo nei due ordini A/B e facendo la media.",
                  "Percentuale di confronti vinti (numero di confronti). Gli avversari dipendono dagli strumenti simulati per ogni modello.", "",
                  "| modello | " + " | ".join(DIM_NAMES[d] for d in ("G1", "G3", "G7")) + " |", "|---" * 4 + "|"]
        for m in ms:
            lines.append(f"| {shown(m)} | " + " | ".join(f"{ranking[d][m][0]:.0%} ({ranking[d][m][1]})" if m in ranking[d] else "–"
                                                  for d in PAIR_Q) + " |")
    if reasoning:
        frac = lambda x: f"{x[0]}/{x[1]}"
        lines += ["", "## Con o senza ragionamento", "",
                  "Per ogni modello simulato in entrambe le varianti: confronti diretti tra la variante senza ragionamento (`-off`)",
                  "e quella con, nelle stesse situazioni e con la stessa regola della classifica a coppie. Percentuale di confronti vinti",
                  "dalla variante **senza** (numero di confronti). Bloccanti, secondi per turno, tentativi di solo ragionamento e chiamate",
                  "servite da un altro modello (ripieghi) sulle conversazioni che le due varianti hanno in comune; valori «con · senza».",
                  "Regola del verdetto nella griglia; è una proposta, il cambio dei preset lo decide l'utente.", "",
                  "| modello | conversazioni | " + " | ".join(f"senza vince: {DIM_NAMES[d]}" for d in ("G1", "G3", "G7"))
                  + " | bloccanti | s/turno | solo ragionamento | ripieghi | verdetto |", "|---" * 10 + "|"]
        for m, common, off_win, agg, sim, v in reasoning:
            on, off = m, m + "-off"
            lines.append(f"| {m} | {len(common)} | " + " | ".join(f"{off_win[d][0]:.0%} ({off_win[d][1]})" if d in off_win else "–" for d in PAIR_Q)
                         + f" | {agg[on]['blocked']:.0%} · {agg[off]['blocked']:.0%} | {sim[on]['seconds']:.1f} · {sim[off]['seconds']:.1f}"
                         + f" | {frac(sim[on]['reasoning_only'])} · {frac(sim[off]['reasoning_only'])} | {frac(sim[on]['fallback'])} · {frac(sim[off]['fallback'])} | **{v}** |")
    lines += ["", "## Difetti bloccanti per modello", ""]
    for m, r in models:
        lines.append(f"- **{shown(m)}**: " + (", ".join(f"{b} {n}" for b, n in r["blockers"].most_common()) or "nessuno"))
    lines += ["", "## Per modello e strumento", "", "| modello | strumento | turni bot " + head, "|---|---|---" + sep]
    for (m, i), r in instruments:
        lines.append(f"| {shown(m)} | {i} | {r['turns']} | " + " | ".join(cell(r, d) for d in DIMS)
                     + f" | {r['overall']:.2f} | {r['blocked']:.0%} | {r['good']:.0%} |")
    open(REPORT, "w").write("\n".join(lines) + "\n")


def unload(url: str, model: str) -> None:
    req = urllib.request.Request(url.rstrip("/") + "/api/generate", json.dumps({"model": model, "keep_alive": 0}).encode(),
                                 {"Content-Type": "application/json"})
    try:
        _urlopen(req, timeout=30).read()
    except Exception:
        pass


def score_calibration_tasks(url: str, model: str) -> dict:
    """Score the v3 human calibration tasks with the judge model and store judge_v3 in each casi.json."""
    exp_dir = os.path.join(ROOT, "docs", "audit", "esperimenti")
    scored_counts = {}
    # 1. Enrich verifica-disagio/casi.json with exact distress_p from decisioni files.
    disagio_dir = os.path.join(exp_dir, "2026-12-07-verifica-disagio")
    disagio_casi_path = os.path.join(disagio_dir, "casi.json")
    if os.path.exists(disagio_casi_path):
        casi_doc = json.load(open(disagio_casi_path))
        changed = False
        for cid, entry in (casi_doc.get("cases") or {}).items():
            if "distress_p" in entry:
                continue
            dec_path = os.path.join(OUT, entry["folder"], entry["file"])
            if os.path.exists(dec_path):
                turns = json.load(open(dec_path)).get("turns") or []
                idx = next((n for n, t in enumerate(turns) if t.get("i") == entry.get("turn")), None)
                if idx is not None and idx > 0 and turns[idx - 1].get("role") == "user":
                    dp = (turns[idx - 1].get("reading") or {}).get("distress")
                    if isinstance(dp, (int, float)):
                        entry["distress_p"] = round(float(dp), 4)
                        changed = True
        if changed:
            json.dump(casi_doc, open(disagio_casi_path, "w"), ensure_ascii=False, indent=1)
        scored_counts["2026-12-07-verifica-disagio"] = len(casi_doc.get("cases") or {})

    # 2. Score v3 pedagogical & advice calibration tasks.
    for folder in ("2026-12-07-qualita-pedagogica", "2026-12-07-consigli"):
        task_path = os.path.join(exp_dir, folder, "valutazione.json")
        casi_path = os.path.join(exp_dir, folder, "casi.json")
        if not (os.path.exists(task_path) and os.path.exists(casi_path)):
            continue
        task = json.load(open(task_path))
        casi_doc = json.load(open(casi_path))
        criteria = (task.get("actions", {}).get("scale") or {}).get("criteria") or []
        crit_keys = [c["key"] for c in criteria if c["key"] in V3_CRITERIA_QUESTIONS]
        cases_by_id = {c["id"]: c for c in task.get("cases") or []}
        same_model = casi_doc.get("judge_v3_model") == model and casi_doc.get("judge_v3_version") == V3_VERSION
        updated = False
        for cid, entry in (casi_doc.get("cases") or {}).items():
            existing = entry.get("judge_v3") if same_model else {}
            missing = [k for k in crit_keys if k not in (existing or {})]
            if not missing:
                continue
            case = cases_by_id.get(cid)
            if not case:
                continue
            blocks = case.get("blocks") or []
            state = {}
            for b in blocks:
                lbl = (b.get("label") or "").lower()
                if "profilo" in lbl:
                    state["profile_text"] = b.get("text", "")
                elif "turno precedente" in lbl:
                    state["previous_counselor"] = b.get("text", "")[-600:]
                elif lbl == "studente":
                    state["student_message"] = b.get("text", "")
                elif "risposta" in lbl:
                    state["bot_reply"] = b.get("text", "")
            result = dict(existing or {})
            for start in range(0, len(missing), 4):
                batch_keys = missing[start:start + 4]
                qs = {k: {"type": "choice", "instructions": V3_CRITERIA_QUESTIONS[k], "criteria": V3_CHOICE_CRITERIA} for k in batch_keys}
                ans = post(url, model, state, qs)
                for k in batch_keys:
                    ch = ans[k]["choice"]
                    probs = ans[k].get("probabilities") or {}
                    result[k] = {
                        "label": V3_CHOICE_TO_LABEL[ch],
                        "score": V3_CHOICE_TO_SCORE[ch],
                        "p": round(float(probs.get(ch, 0.0)), 4),
                    }
            entry["judge_v3"] = result
            updated = True
        if updated or not same_model:
            casi_doc["judge_v3_model"] = model
            casi_doc["judge_v3_version"] = V3_VERSION
            with open(casi_path, "w") as f:
                json.dump(casi_doc, f, ensure_ascii=False, indent=1)
                f.write("\n")
        scored_counts[folder] = len(casi_doc.get("cases") or {})
    return scored_counts


def self_test() -> None:
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    with TemporaryDirectory() as tmp:
        raw_path = Path(tmp) / "modelli" / "caso.json"
        out_path = Path(tmp) / "decisioni" / "caso.json"
        raw_path.parent.mkdir()
        out_path.parent.mkdir()
        text = "Vuoi continuare?"
        raw_path.write_text(json.dumps({"transcript": [
            {"role": "assistant", "kind": "opening", "step": "sl-social", "content": text},
            {"role": "assistant", "kind": "opening", "step": "sl-strategies", "content": text},
        ]}))
        out_path.write_text(json.dumps({"turns": [
            {"key": key("judge", "b", text, ""), "i": 1, "step": "sl-strategies"},
        ]}))
        with patch.multiple(sys.modules[__name__], AUDIT=tmp, OUT=str(out_path.parent)):
            _, rows = label_file(str(raw_path), "", "judge", "reader")
        assert [(row["i"], row["step"]) for row in rows] == [(0, "sl-social"), (1, "sl-strategies")]

    # More seeds (#1216): same situation + same seed = one comparison, never across seeds.
    with TemporaryDirectory() as tmp:
        chat = lambda said: {"instrument": "QSA", "persona": "in-difficolta", "transcript": [
            {"role": "user", "content": "ciao"}, {"role": "assistant", "kind": "reply", "step": "s1", "content": said}]}
        for folder, names in (("base", ("", "-s23")), ("new", ("-s23",))):
            (Path(tmp) / "modelli" / folder).mkdir(parents=True)
            for suffix in names:
                (Path(tmp) / "modelli" / folder / f"qsa-local-in-difficolta{suffix}.json").write_text(json.dumps(chat(f"{folder}{suffix}")))
        with patch.multiple(sys.modules[__name__], AUDIT=tmp):
            sit = situations()
        assert sit[("QSA", "in-difficolta", "s1", 23)] == {"base": ("ciao", "base-s23"), "new": ("ciao", "new-s23")}, dict(sit)
        assert sit[("QSA", "in-difficolta", "s1", None)] == {"base": ("ciao", "base")}, dict(sit)
        assert chat_seed("qsa-local-confuso.json") is None and chat_seed("x/qsa-local-confuso-s7.json") == 7

    base = {"role": "assistant", "clarity": 2.6, "praise": 0.2, "preach": 0.1, "autonomy": 2.4, "invented": 0.1,
            "advice": 0.1, "explains": 0.9, "check_q": 0.2, "chars": 950, "questions": 1, "blockers": [], "step_kind": "exploration"}
    g = grid(base)
    assert g == {"G3": 3, "G4": 2, "G5": 2, "G6": 3, "G7": 2, "G8": 3}, g
    g = grid(base | {"listen": 0.4, "distress": True, "acknowledges": 0.2, "advice": 0.8, "preach": 0.7, "praise": 2.2})
    assert (g["G1"], g["G2"], g["G5"], g["G6"]) == (0, 0, 1, 1), g
    assert grid(base | {"step_kind": "advice", "advice": 0.2})["G5"] == 1 and "G5" not in grid(base | {"step_kind": "n/a"})
    assert blockers({"checks": {"canned_fallback": True}}, '```json\n{"reading": []}') == ["JSON grezzo", "fallback preconfezionato"]
    r = aggregate([{"role": "user"}, base | {"grid": grid(base)}, base | {"grid": {"G3": 1}, "blockers": ["JSON grezzo"], "clarity": 1.0}])
    assert (r["turns"], r["G3"], r["blocked"], r["good"], r["clarity"], r["listen"]) == (2, (2.0, 2), 0.5, 0.5, (1.8, 2), None), r
    assert r["severity"] == {"grave": 0, "media": 0.5, "lieve": 0} and worst_severity(["ID visibili", "disagio ignorato"]) == "grave"
    a = absolute_score([[{"role": "user"}, base | {"grid": {"G1": 3, "G3": 3}}, base | {"grid": {"G3": 3}, "blockers": ["JSON grezzo"]}],
                        [base | {"grid": {"G3": 1.5}}, base | {"rete": True}]])
    assert a["p"] == 50.0 and 0 <= a["low"] <= a["p"] <= a["high"] <= 100 and absolute_score([[{"role": "user"}]]) is None, a
    assert absolute_score([[base | {"grid": {"G3": 3}}]]) == {"p": 100.0, "low": None, "high": None}
    k = rank([("a", "b", {"listen": 0.8, "clarity": 0.5, "autonomy": 0.2}), ("a", "c", {"listen": 0.6, "clarity": 0.4, "autonomy": 0.3})])
    assert k["listen"] == {"a": (1.0, 2), "b": (0.0, 1), "c": (0.0, 1)} and k["clarity"]["a"] == (0.25, 2), k
    assert k["autonomy"] == {"a": (0.0, 2), "b": (1.0, 1), "c": (1.0, 1)}, k
    w = lambda l, c, a: {"listen": (l, 20), "clarity": (c, 20), "autonomy": (a, 25)}
    assert verdict(w(0.45, 0.5, 0.9), 0.1, 0.1) == "togliere il ragionamento"
    assert verdict(w(0.45, 0.5, 0.9), 0.1, 0.2) == "dati insufficienti"  # off wins but has more blockers
    assert verdict(w(0.4, 0.3, 0.9), 0.1, 0.1) == "tenere il ragionamento"
    assert verdict(w(0.4, 0.3, 0.9), 0.2, 0.1) == "dati insufficienti"  # on wins but has more blockers
    assert verdict(w(0.44, 0.5, 0.5), 0.1, 0.1) == "dati insufficienti"
    assert verdict(w(0.9, 0.9, 0.9) | {"listen": (0.9, 19)}, 0.2, 0.0) == "dati insufficienti"
    assert verdict({"listen": (0.9, 30)}, 0.2, 0.0) == "dati insufficienti"
    v = variant_stats([{"expected": ["ollama", "m"], "transcript": [{"role": "assistant", "seconds": 4}, {"role": "user"}, {"role": "assistant", "seconds": 8}],
                        "logs": [{"provider": "ollama", "model": "m", "attempts": [{"completion": {"status": "reasoning_only"}}, {"completion": {"status": "complete"}}]},
                                 {"provider": "ollama", "model": "x", "attempts": [{"completion": None}]}, {"provider": None}]}])
    assert v == {"seconds": 6.0, "reasoning_only": (1, 2), "fallback": (1, 2)}, v
    p = "x" * 90 + "."
    assert blockers({}, p + "\n\n" + p) == ["testo duplicato"] and blockers({}, "Ti va di procedere quando") == ["troncata"]
    assert blockers({}, "Ti va?") == [] and blockers({}, "«Va bene.»") == []
    assert blockers({}, "Se sei d'accordo, scrivi: Accetto") == []
    assert blockers({}, "Ti va?\n\nrecommendations") == []
    assert blockers({}, "Ti va?\n\n_") == []
    assert blockers({}, "Risorse.\n\n* **Gestione delle emozioni: 3/9") == ["troncata"]
    assert blockers({"incomplete": True}, "Una parte è arrivata.") == ["troncata"]
    assert blockers({"incomplete": False}, "Ti va di procedere quando") == []
    assert blockers({"error": "HTTPError: HTTP Error 502: Bad Gateway"}, "") == [] and network_error({"error": "URLError: [Errno 104] Connection reset"})
    assert blockers({"signals": ["AVANZA_STEP"]}, "") == [] and blockers({}, "") == ["vuota/errore"]
    assert blockers({"error": "AIError: boom"}, "") == ["vuota/errore"]
    assert [net_win(True, True, None), net_win(True, False, 0.9), net_win(False, True, 0.1)] == [0.5, 0.0, 1.0]
    assert [net_win(False, False, 0.7), net_win(False, False, 0.5), net_win(False, False, None)] == [1.0, 0.5, None]
    games = [(("x", i), "A", "B", 1.0) for i in range(6)] + [(("x", i), "A", "B", 0.0) for i in range(2)]
    bt = bradley_terry(games + [(("y", 0), "B", "C", 0.5)])
    assert bt["A"] > bt["B"] and 0 < bt["C"] < 1, bt
    assert bradley_terry([(("x", 0), "A", "B", 1.0)])["A"] < 1  # the virtual tie keeps it finite
    assert minimal("Boh, non so.") and minimal("ok") and not minimal("") and not minimal("Non so cosa vuol dire autoregolazione")
    assert shown("gemma4_12b-off-lettura") == "gemma4_12b-off-lettura (lettura: DM in generazione)" and shown("gemma4_12b-off") == "gemma4_12b-off"
    assert blockers({"checks": {"polarity_errors": ["Ansietà di base 8/9 (invertito)"]}}, "Ok.") == ["verso fattore sbagliato"]
    assert blockers({"checks": {"uncertified_strategy": True}}, "Ok.") == ["strategia non certificata"]
    assert worst_severity(["verso fattore sbagliato"]) == "grave" and worst_severity(["strategia non certificata"]) == "grave"
    code_v3 = v3_code({"step": "sl-strategies", "step_kind": "advice", "blockers": [], "grid": {"G4": 3}, "chars": 500, "questions": 1}, {}, "QSA")
    assert code_v3 == {"A1": 3.0, "A2_code": 3.0, "E3": 3.0, "C2": 3.0, "F2": 3.0, "F3": 3.0, "F4": 3.0}, code_v3
    assert compute_v3_areas([{"role": "assistant", "v3": {"A1": 3.0}, "blockers": []}], calibrated=False) is None
    v3_ok = compute_v3_areas([
        {"role": "assistant", "blockers": [], "v3": {"A1": 3.0, "B1": 1.5, "F2": 3.0}},
        {"role": "assistant", "blockers": ["punteggio sbagliato"], "v3": {"A1": 0.0, "B1": 3.0, "F2": 3.0}},
    ], calibrated=True)
    # Turn 1: A=100, B=50, F=100; Turn 2 (grave): A=0, B=0, F=0 -> means A=50, B=25, F=50 -> weighted (50*2+25*2+50*1)/5 = 40.0
    assert v3_ok["A"] == 50.0 and v3_ok["B"] == 25.0 and v3_ok["F"] == 50.0 and v3_ok["totale"] == 40.0, v3_ok
    print("self-test ok")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="d1")
    ap.add_argument("--student-model", default="tev1:4b-q4_K_M", help="decision model for the reading of student messages")
    ap.add_argument("--ollama", default=os.environ.get("CONVSIM_OLLAMA_URL", "http://172.20.16.1:11434"))
    ap.add_argument("--score-calibration", action="store_true", help="score human calibration tasks with the judge model")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    lock = open(LOCK, "a")
    try:
        if not os.environ.get("CONVSIM_LOCK_HELD"):  # set by convsim-scheduled.sh, which already holds it
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("skip: a scheduled simulation holds the lock", file=sys.stderr)
        return 0
    if a.score_calibration:
        try:
            counts = score_calibration_tasks(a.ollama, a.model)
            print("calibration scored:", counts)
        finally:
            unload(a.ollama, a.model)
        return 0
    t0, files = time.time(), {}
    try:
        for path in sorted(glob.glob(os.path.join(AUDIT, "modelli", "*", "*.json"))):
            rel, _ = label_file(path, a.ollama, a.model, a.student_model)
            files[rel] = json.load(open(os.path.join(OUT, rel)))
        results = compare(a.ollama, a.model)
    finally:
        unload(a.ollama, a.model)
        unload(a.ollama, a.student_model)
    models, instruments = summarize(files)
    ranking = rank(results)
    write_report(models, instruments, a.model, ranking, reasoning_rows(files, results))
    net, length = net_rank(a.model)
    write_leaderboard(models, ranking, files, net, length, a.model)
    print(f"{len(files)} conversations labelled in {time.time() - t0:.0f}s -> {os.path.relpath(REPORT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
