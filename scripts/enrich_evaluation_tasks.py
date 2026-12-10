#!/usr/bin/env python3
"""Enrich human evaluation tasks (valutazione.json) with untruncated previous turns
and blinded context sidecars (contesto.json: student notebook, score profile, prior chat turns).

Usage:
  python3 scripts/enrich_evaluation_tasks.py
  python3 scripts/enrich_evaluation_tasks.py --self-test
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rating_task import STEP_LABELS  # noqa: E402
from simulate_conversations import FACTORS, INVERTED, PROFILES, STUDENTS, profile_for  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_AUDIT = os.path.join(ROOT, "docs", "audit")

NOTEBOOK_LABELS = (
    ("context", "Scuola / contesto"),
    ("goal", "Obiettivo"),
    ("main_difficulty", "Difficoltà principale"),
    ("strengths", "Punti di forza"),
    ("notes", "Note"),
    ("age", "Età"),
)


def _atomic_write(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def _canonical_instrument(instrument: str) -> str:
    upper = (instrument or "").strip().upper()
    return next((k for k in FACTORS if k.upper() == upper), instrument or "")


def notebook_fields(persona: str) -> list[dict]:
    nb = (STUDENTS.get(persona or "") or {}).get("notebook") or {}
    out = []
    for key, label in NOTEBOOK_LABELS:
        val = nb.get(key)
        if val is not None and str(val).strip():
            out.append({"label": label, "value": str(val).strip()})
    return out


def profile_factors(instrument: str, conv: dict, persona: str) -> list[dict]:
    canon = _canonical_instrument(instrument)
    factors = FACTORS.get(canon)
    if not factors:
        return []
    scores_all = conv.get("scores") if isinstance(conv.get("scores"), dict) else {}
    score_map = None
    for k, v in scores_all.items():
        if isinstance(v, dict) and k.upper() == canon.upper():
            score_map = v
            break
    if score_map is None:
        prof_name = profile_for(persona, conv.get("profile") or "default")
        score_map = (PROFILES.get(prof_name) or {}).get(canon) or {}
    inv_set = INVERTED.get(canon, set())
    out = []
    for code, (name, default_score) in factors.items():
        raw_val = score_map.get(code, default_score)
        try:
            score = int(raw_val)
        except (TypeError, ValueError):
            score = int(default_score)
        inverted = code in inv_set
        if canon.upper() == "RIASEC":
            max_score = 40
            band = ""
        else:
            max_score = 9
            high = "area di crescita" if inverted else "punto di forza"
            low = "punto di forza" if inverted else "area di crescita"
            band = low if score <= 3 else ("nella media" if score <= 6 else high)
        out.append({
            "code": code,
            "name": name,
            "score": score,
            "max_score": max_score,
            "band": band,
            "inverted": inverted,
        })
    return out


def backfill_barra_casi(audit_dir: str) -> bool:
    """Create 2026-12-06-barra-domande/casi.json if missing by matching bot replies in modelli/*/*.json."""
    task_dir = os.path.join(audit_dir, "esperimenti", "2026-12-06-barra-domande")
    task_path = os.path.join(task_dir, "valutazione.json")
    casi_path = os.path.join(task_dir, "casi.json")
    if os.path.exists(casi_path) or not os.path.exists(task_path):
        return False

    by_bot: dict[str, list[dict]] = {}
    modelli_root = os.path.join(audit_dir, "conversazioni-simulate", "modelli")
    paths = sorted(glob.glob(os.path.join(modelli_root, "*", "*.json")))
    # Prefer baseline non-"-x-" folders first.
    paths.sort(key=lambda p: ("-x-" in os.path.basename(os.path.dirname(p)), p))
    for path in paths:
        folder = os.path.basename(os.path.dirname(path))
        fname = os.path.basename(path)
        try:
            conv = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        transcript = conv.get("transcript") or []
        for idx, t in enumerate(transcript):
            if not isinstance(t, dict) or t.get("role") != "assistant":
                continue
            text = (t.get("content") or "").strip()
            if not text:
                continue
            prev_user = (transcript[idx - 1].get("content") or "").strip() if idx > 0 and transcript[idx - 1].get("role") == "user" else ""
            by_bot.setdefault(text, []).append({
                "folder": folder,
                "file": fname,
                "turn": idx,
                "step": t.get("step") or "",
                "instrument": conv.get("instrument") or fname.split("-")[0].upper(),
                "persona": conv.get("persona") or "",
                "user": prev_user,
            })

    task = json.load(open(task_path, encoding="utf-8"))
    cases_map: dict[str, dict] = {}
    for case in task.get("cases") or []:
        cid = case["id"]
        blocks = case.get("blocks") or []
        bot_txt = next((b["text"].strip() for b in blocks if isinstance(b, dict) and "bot" in (b.get("label") or "").lower()), "")
        stu_txt = next((b["text"].strip() for b in blocks if isinstance(b, dict) and (b.get("label") or "").lower() == "studente"), "")
        matches = by_bot.get(bot_txt) or []
        chosen = None
        if matches:
            chosen = next((m for m in matches if stu_txt and m["user"] == stu_txt), matches[0])
        if chosen:
            cases_map[cid] = {
                "folder": chosen["folder"],
                "file": chosen["file"],
                "turn": chosen["turn"],
                "step": chosen["step"],
                "instrument": chosen["instrument"],
                "persona": chosen["persona"],
            }
    if not cases_map:
        return False
    _atomic_write(casi_path, {"cases": cases_map})
    return True


def enrich_task_dir(task_dir: str, audit_dir: str) -> tuple[int, int]:
    """Untruncate previous turn in valutazione.json and write blinded contesto.json. Returns (enriched, total)."""
    task_path = os.path.join(task_dir, "valutazione.json")
    casi_path = os.path.join(task_dir, "casi.json")
    if not os.path.exists(task_path) or not os.path.exists(casi_path):
        return 0, 0
    task = json.load(open(task_path, encoding="utf-8"))
    casi_doc = json.load(open(casi_path, encoding="utf-8"))
    casi_cases = casi_doc.get("cases") if isinstance(casi_doc.get("cases"), dict) else {}

    modelli_root = os.path.join(audit_dir, "conversazioni-simulate", "modelli")
    contesto_cases: dict[str, dict] = {}
    enriched = 0
    total = len(task.get("cases") or [])

    for case in task.get("cases") or []:
        cid = case["id"]
        info = casi_cases.get(cid)
        if not isinstance(info, dict):
            continue
        folder = info.get("folder") or ""
        fname = info.get("file") or ""
        turn_idx = info.get("turn")
        if not folder or not fname or not isinstance(turn_idx, int):
            continue
        conv_path = os.path.join(modelli_root, folder, fname)
        if not os.path.exists(conv_path):
            continue
        conv = json.load(open(conv_path, encoding="utf-8"))
        transcript = conv.get("transcript") or []
        if not 0 <= turn_idx < len(transcript):
            continue

        prev_bot_idx = next((j for j in range(turn_idx - 2, -1, -1) if transcript[j].get("role") == "assistant"), None)
        prev_bot_text = (transcript[prev_bot_idx].get("content") or "") if prev_bot_idx is not None else ""

        blocks = list(case.get("blocks") or [])
        prev_block = next((b for b in blocks if isinstance(b, dict) and "turno precedente" in (b.get("label") or "").lower()), None)
        if prev_block is not None:
            if prev_bot_text:
                prev_block["text"] = prev_bot_text
        elif prev_bot_text:
            stu_pos = next((idx for idx, b in enumerate(blocks) if isinstance(b, dict) and (b.get("label") or "").lower() == "studente"), len(blocks))
            blocks.insert(stu_pos, {"label": "Counselor, turno precedente (contesto)", "text": prev_bot_text, "markdown": True})
        case["blocks"] = blocks

        history_end = prev_bot_idx if prev_bot_idx is not None else max(0, turn_idx - 1)
        history = [
            {
                "n": idx + 1,
                "role": t.get("role"),
                "step": STEP_LABELS.get(t.get("step") or "", t.get("step") or ""),
                "text": t.get("content") or "",
            }
            for idx, t in enumerate(transcript[:history_end])
            if isinstance(t, dict) and t.get("role") in ("assistant", "user") and (t.get("content") or "").strip()
        ]
        inst = info.get("instrument") or conv.get("instrument") or ""
        persona = info.get("persona") or conv.get("persona") or ""
        contesto_cases[cid] = {
            "instrument": _canonical_instrument(inst),
            "notebook": notebook_fields(persona),
            "profile": profile_factors(inst, conv, persona),
            "history": history,
        }
        enriched += 1

    _atomic_write(task_path, task)
    _atomic_write(os.path.join(task_dir, "contesto.json"), {"cases": contesto_cases})
    return enriched, total


def enrich_all(audit_dir: str = DEFAULT_AUDIT) -> dict[str, tuple[int, int]]:
    backfill_barra_casi(audit_dir)
    results = {}
    exp_root = os.path.join(audit_dir, "esperimenti")
    for path in sorted(glob.glob(os.path.join(exp_root, "*", "valutazione.json"))):
        tdir = os.path.dirname(path)
        if os.path.exists(os.path.join(tdir, "casi.json")):
            results[os.path.basename(tdir)] = enrich_task_dir(tdir, audit_dir)
    return results


def self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        mod_dir = os.path.join(tmp, "conversazioni-simulate", "modelli", "secret-model-x")
        exp_dir = os.path.join(tmp, "esperimenti", "2026-12-sample")
        os.makedirs(mod_dir, exist_ok=True)
        os.makedirs(exp_dir, exist_ok=True)

        full_prev = "Prima parte lunga " * 60 + "Domanda finale importantissima?"
        conv = {
            "instrument": "QSA",
            "persona": "confuso",
            "profile": "default",
            "transcript": [
                {"role": "assistant", "step": "intro", "content": "Ciao iniziale."},
                {"role": "user", "step": "intro", "content": "Ciao!"},
                {"role": "assistant", "step": "cognitive", "content": full_prev},
                {"role": "user", "step": "cognitive", "content": "Non ho capito la fine."},
                {"role": "assistant", "step": "cognitive", "content": "Risposta target da valutare."},
                {"role": "user", "step": "affective", "content": "Turno futuro da non mostrare."},
            ],
        }
        json.dump(conv, open(os.path.join(mod_dir, "qsa-local-confuso.json"), "w"))
        casi = {
            "cases": {
                "p01": {"folder": "secret-model-x", "file": "qsa-local-confuso.json", "turn": 4,
                        "instrument": "QSA", "persona": "confuso", "judge_v3": {"specchio": {"label": "sì"}}}
            }
        }
        json.dump(casi, open(os.path.join(exp_dir, "casi.json"), "w"))
        task = {
            "id": "sample",
            "title": "Sample",
            "cases": [{
                "id": "p01",
                "meta": {"Questionario": "QSA"},
                "blocks": [
                    {"label": "Counselor, turno precedente (contesto)", "text": "Prima parte lunga […]", "markdown": True},
                    {"label": "Studente", "text": "Non ho capito la fine.", "markdown": False},
                    {"label": "Risposta da valutare", "text": "Risposta target da valutare.", "markdown": True},
                ],
            }],
            "actions": {"scale": {"key": "voti", "points": 3, "labels": ["no", "in parte", "sì"], "criteria": [{"key": "a", "label": "A"}]}},
        }
        json.dump(task, open(os.path.join(exp_dir, "valutazione.json"), "w"))

        res = enrich_all(tmp)
        assert res == {"2026-12-sample": (1, 1)}, res
        new_task = json.load(open(os.path.join(exp_dir, "valutazione.json")))
        prev_txt = new_task["cases"][0]["blocks"][0]["text"]
        assert prev_txt == full_prev and "[…]" not in prev_txt
        ctx = json.load(open(os.path.join(exp_dir, "contesto.json")))["cases"]["p01"]
        assert len(ctx["history"]) == 2 and ctx["history"][-1]["text"] == "Ciao!"
        assert all("Turno futuro" not in h["text"] for h in ctx["history"])
        assert any(f["label"] == "Obiettivo" and "fisica" in f["value"] for f in ctx["notebook"])
        assert any(f["code"] == "A1" and f["inverted"] is True for f in ctx["profile"])
        assert json.load(open(os.path.join(exp_dir, "casi.json"))) == casi
        leaked = json.dumps({"t": new_task, "c": ctx})
        assert "secret-model-x" not in leaked and "confuso" not in leaked, leaked
    print("self-test ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--audit-dir", default=DEFAULT_AUDIT)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    results = enrich_all(args.audit_dir)
    for folder, (n, total) in sorted(results.items()):
        print(f"{folder}: {n}/{total} enriched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
