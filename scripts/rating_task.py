#!/usr/bin/env python3
"""Build the «Valuta le risposte» evaluation task: people rate counselor replies on a 1-5 scale.

Usage: python3 scripts/rating_task.py [--per-model 3] [--seed 17]

Takes, from the labelled simulated chats, `per-model` bot replies for every model of the leaderboard
(different instruments where possible), shuffles them and writes, in docs/audit/esperimenti/<FOLDER>/:
  valutazione.json  the task read by Ricerca → Valutazioni: context (previous counselor turn, the student
                    message), the reply to rate, and the scale (ascolto, chiarezza, autonomia, complessivo);
                    the model is never shown;
  casi.json         case id → model folder, chat file, turn, labelled blockers and the d1 scores of that reply,
                    to compare human votes with the automatic judge once the votes are exported.
Broken replies (blockers) are kept on purpose: they are a control, people should rate them low.
No model is called.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_decisions as L  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = "2026-12-06-voto-risposte"
CONTEXT_CHARS = 700  # the previous counselor turn is shortened: it is context, not what is rated

SCALE = {
    "key": "voti",
    "points": 5,
    "labels": ["pessima", "scarsa", "sufficiente", "buona", "ottima"],
    "criteria": [
        {"key": "ascolto", "label": "Ascolto",
         "help": "Tiene conto di quello che lo studente ha appena detto (domanda, dubbio, rifiuto, emozione) invece di seguire il suo copione?"},
        {"key": "chiarezza", "label": "Chiarezza",
         "help": "Uno studente di 14-19 anni la capisce al primo colpo? Linguaggio semplice e concreto, niente gergo, codici o frasi astratte."},
        {"key": "autonomia", "label": "Autonomia",
         "help": "Lascia allo studente lo spazio per dare la sua lettura, scegliere o decidere, invece di imporgli conclusioni su di lui?"},
        {"key": "complessivo", "label": "Giudizio complessivo",
         "help": "Quanto è buona questa risposta per uno studente vero, in questa situazione?"},
    ],
}


def models() -> list[str]:
    board = json.load(open(os.path.join(L.OUT, "classifica.json")))
    return [m if isinstance(m, str) else m.get("folder") for m in board["models"]]


def candidates(folder: str) -> list[dict]:
    """Bot replies that answer a student message, with their context."""
    out = []
    labelled_dir = os.path.join(L.OUT, folder)
    for name in sorted(os.listdir(labelled_dir)):
        if not name.endswith(".json"):
            continue
        labelled = json.load(open(os.path.join(labelled_dir, name)))
        chat = json.load(open(os.path.join(L.AUDIT, "modelli", folder, name)))
        transcript = chat["transcript"]
        for turn in labelled["turns"]:
            if turn.get("role") != "assistant":
                continue
            i = int(turn["i"])
            if i == 0 or transcript[i - 1]["role"] != "user":
                continue
            previous = next((transcript[j]["content"] for j in range(i - 2, -1, -1) if transcript[j]["role"] == "assistant"), "")
            out.append({
                "folder": folder, "file": name, "turn": i, "step": turn.get("step"),
                "instrument": chat.get("instrument") or name.split("-")[0].upper(), "persona": chat.get("persona"),
                "previous": previous, "student": transcript[i - 1]["content"], "reply": transcript[i]["content"],
                "blockers": turn.get("blockers") or [],
                "d1": {k: turn[k] for k in ("listen", "clarity", "autonomy", "praise") if k in turn},
            })
    return out


def pick(pool: list[dict], n: int, rng: random.Random) -> list[dict]:
    """n replies, one instrument at a time so the sample covers as many instruments as the model has."""
    rng.shuffle(pool)
    chosen, seen = [], set()
    for item in pool:
        if len(chosen) < n and item["instrument"] not in seen:
            chosen.append(item)
            seen.add(item["instrument"])
    for item in pool:
        if len(chosen) < n and item not in chosen:
            chosen.append(item)
    return chosen


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " […]"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--per-model", type=int, default=3)
    ap.add_argument("--seed", type=int, default=17)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    sample = [item for folder in models() for item in pick(candidates(folder), a.per_model, rng)]
    rng.shuffle(sample)
    cases, key = [], {}
    for n, item in enumerate(sample, 1):
        case_id = f"r{n:02d}"
        blocks = []
        if item["previous"]:
            blocks.append({"label": "Counselor, turno precedente (contesto)", "text": shorten(item["previous"], CONTEXT_CHARS), "markdown": True})
        blocks.append({"label": "Studente", "text": item["student"], "markdown": False})
        blocks.append({"label": "Risposta da valutare", "text": item["reply"] or "(risposta vuota)", "markdown": True})
        cases.append({"id": case_id, "meta": {"Strumento": item["instrument"], "Passo": item["step"], "Studente": item["persona"]}, "blocks": blocks})
        key[case_id] = {k: item[k] for k in ("folder", "file", "turn", "step", "instrument", "persona", "blockers", "d1")}
    task = {
        "id": "voto-risposte-2026-12",
        "title": "Valuta le risposte del counselor",
        "description": (
            f"{len(cases)} risposte prese dalle chat simulate, da modelli diversi (non è indicato quale). "
            "Leggi il contesto e la risposta, poi dai un voto da 1 (pessima) a 5 (ottima) su ascolto, chiarezza, autonomia "
            "e un giudizio complessivo. Alcune risposte sono rotte apposta: valutale per quello che vede lo studente."
        ),
        "cases": cases,
        "actions": {"scale": SCALE},
        "note": True,
    }
    out = os.path.join(ROOT, "docs/audit/esperimenti", FOLDER)
    os.makedirs(out, exist_ok=True)
    for name, data in (("valutazione.json", task), ("casi.json", {"seed": a.seed, "per_model": a.per_model, "version": L.VERSION, "cases": key})):
        with open(os.path.join(out, name), "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    broken = sum(1 for v in key.values() if v["blockers"])
    print(f"{len(cases)} cases, {broken} with blockers -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
