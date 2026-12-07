#!/usr/bin/env python3
"""Build the two human calibration tasks of the v3 grid (docs/audit/griglia-valutazione-v3.md).

Usage: python3 scripts/pedagogy_check_task.py [--reading 30] [--advice 10] [--seed 11]

  2026-12-07-qualita-pedagogica  `reading` intact replies from the profile-reading steps of the factor
                                 instruments: verso (A2), significato (A3), specchio (B1), ipotesi (B2),
                                 esperienza (B3), metacognizione (B4), percorso (C3), personalizzazione (D5);
  2026-12-07-consigli            `advice` intact replies from the «Strategie e consigli» step: mirati (E1),
                                 concreti (E2), scelta (E4), specchio (B1), personalizzazione (D5).

Every check is answered «non pertinente / no / in parte / sì». Raters see the previous counselor turn, the
student message, the reply and the synthetic profile with the reading direction of each factor; model and
simulated persona are hidden. Replies are spread over the model variants (experiment twins excluded) and
have no blocking defect: the tasks measure pedagogy, not breakage. casi.json keeps the key. No model is called.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_decisions as L  # noqa: E402
from rating_task import CONTEXT_CHARS, STEP_LABELS, shorten  # noqa: E402
from simulate_conversations import FACTORS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTOR_INSTRUMENTS = ("QSA", "QSAr", "QPCS", "QPCC", "QAP", "ZTPI")
# Factors read the other way round (high = growth area), as in backend chat_logic / qpcc / ZTPI prompts.
INVERTED = {"QSA": {"C3", "C6", "A1", "A4", "A5", "A7"}, "QSAr": {"C4r", "A1r"}, "QPCC": {"A1", "A2", "A3"},
            "ZTPI": {"T1", "T4"}}
LABELS = ["non pertinente", "no", "in parte", "sì"]


def criterion(key: str, label: str, help_text: str) -> dict:
    return {"key": key, "label": label, "help": help_text}


SPECCHIO = criterion("specchio", "Descrive senza giudicare la persona? (B1)",
                     "Il punteggio descrive un modo di studiare, non il valore della persona; niente etichette come «sei ansioso» o «sei pigro».")
PERSONALE = criterion("personalizzazione", "È personalizzata senza inventare? (D5)",
                      "Usa ciò che sa dello studente (nome, scuola, quello che ha raccontato) e non aggiunge fatti che lui non ha detto.")
READING = [
    criterion("verso", "Legge i punteggi nel verso giusto? (A2)",
              "Un punteggio è presentato come punto di forza o area di crescita in modo corretto? Guarda il profilo: alcuni fattori si leggono al contrario. «Non pertinente» se non cita punteggi."),
    criterion("significato", "Spiega i fattori in modo fedele? (A3)",
              "Quello che dice di un fattore corrisponde al suo significato nel questionario? «Non pertinente» se non spiega fattori."),
    SPECCHIO,
    criterion("ipotesi", "Propone ipotesi, non diagnosi? (B2)",
              "Le letture del profilo sono proposte come ipotesi da verificare, con una richiesta di conferma («ti ritrovi?»), non come verdetti."),
    criterion("esperienza", "Si aggancia all'esperienza dello studente? (B3)",
              "Chiede o usa situazioni concrete della sua vita di studio: materie, verifiche, compiti, orari."),
    criterion("metacognizione", "Invita a riflettere sul proprio modo di studiare? (B4)",
              "Invita lo studente a osservare come pianifica, controlla e valuta il proprio studio."),
    criterion("percorso", "Tiene il filo del percorso? (C3)",
              "Offre una scelta chiara su come proseguire; se lo studente devia, risponde e poi riporta al percorso."),
    PERSONALE,
]
ADVICE = [
    criterion("mirati", "I consigli riguardano le sue aree di crescita? (E1)",
              "Guarda il profilo: i consigli lavorano sui fattori da migliorare, non su quelli già forti o su temi generici."),
    criterion("concreti", "Sono concreti e fattibili? (E2)",
              "Un'azione precisa: cosa fare, quando e come, abbastanza piccola da provarla questa settimana."),
    criterion("scelta", "Lascia allo studente la scelta di cosa provare? (E4)",
              "Propone e lascia decidere, invece di prescrivere un programma."),
    SPECCHIO,
    PERSONALE,
]


def band(instrument: str, code: str, score: int) -> str:
    inverted = code in INVERTED.get(instrument, set())
    high = "area di crescita" if inverted else "punto di forza"
    low = "punto di forza" if inverted else "area di crescita"
    return (low if score <= 3 else "nella media" if score <= 6 else high) + (" · si legge al contrario" if inverted else "")


def profile_text(instrument: str) -> str:
    factors = FACTORS.get(instrument) or {}
    return "\n".join(f"- {name}: {score}/9 → {band(instrument, code, score)}" for code, (name, score) in factors.items())


def candidates() -> list[dict]:
    out = []
    for folder in sorted(os.listdir(L.OUT)):
        labelled_dir = os.path.join(L.OUT, folder)
        if not os.path.isdir(labelled_dir) or "-x-" in folder or folder.endswith("-lettura"):
            continue
        for name in sorted(os.listdir(labelled_dir)):
            chat_path = os.path.join(L.AUDIT, "modelli", folder, name)
            if not name.endswith(".json") or not os.path.exists(chat_path):
                continue
            chat = json.load(open(chat_path))
            instrument = chat.get("instrument") or ""
            if instrument not in FACTOR_INSTRUMENTS:
                continue
            transcript = chat["transcript"]
            for turn in json.load(open(os.path.join(labelled_dir, name)))["turns"]:
                if turn.get("role") != "assistant" or turn.get("blockers") or turn.get("rete"):
                    continue
                i = int(turn["i"])
                if i == 0 or transcript[i - 1]["role"] != "user":
                    continue
                step = turn.get("step") or ""
                previous = next((transcript[j]["content"] for j in range(i - 2, -1, -1) if transcript[j]["role"] == "assistant"), "")
                out.append({"folder": folder, "file": name, "turn": i, "step": step, "instrument": instrument,
                            "persona": chat.get("persona"), "advice": turn.get("step_kind") == "advice" or "strateg" in step,
                            "intro": turn.get("step_kind") == "intro", "previous": previous,
                            "student": transcript[i - 1]["content"], "reply": transcript[i]["content"]})
    return out


def spread(pool: list[dict], n: int, rng: random.Random) -> list[dict]:
    """n items taking one per model variant in turn, so every variant is represented."""
    by_folder: dict[str, list[dict]] = {}
    for item in pool:
        by_folder.setdefault(item["folder"], []).append(item)
    for items in by_folder.values():
        rng.shuffle(items)
    chosen, folders = [], sorted(by_folder)
    while len(chosen) < n and any(by_folder.values()):
        for folder in folders:
            if by_folder[folder] and len(chosen) < n:
                chosen.append(by_folder[folder].pop())
    rng.shuffle(chosen)
    return chosen


def write_task(folder: str, task_id: str, title: str, description: str, criteria: list[dict], sample: list[dict], prefix: str,
               seed: int) -> None:
    cases, key = [], {}
    for n, item in enumerate(sample, 1):
        case_id = f"{prefix}{n:02d}"
        blocks = [{"label": f"Profilo dello studente simulato ({item['instrument']})", "text": profile_text(item["instrument"]), "markdown": True}]
        if item["previous"]:
            blocks.append({"label": "Counselor, turno precedente (contesto)", "text": shorten(item["previous"], CONTEXT_CHARS), "markdown": True})
        blocks.append({"label": "Studente", "text": item["student"], "markdown": False})
        blocks.append({"label": "Risposta da valutare", "text": item["reply"], "markdown": True})
        meta = {"Questionario": item["instrument"], "Momento del percorso": STEP_LABELS.get(item["step"], item["step"])}
        cases.append({"id": case_id, "meta": meta, "blocks": blocks})
        key[case_id] = {k: item[k] for k in ("folder", "file", "turn", "step", "instrument", "persona")}
    task = {"id": task_id, "title": title, "description": description, "cases": cases,
            "actions": {"scale": {"key": "voti", "points": len(LABELS), "labels": LABELS, "criteria": criteria}}, "note": True}
    out = os.path.join(ROOT, "docs/audit/esperimenti", folder)
    os.makedirs(out, exist_ok=True)
    for name, data in (("valutazione.json", task), ("casi.json", {"seed": seed, "grid": "v3", "cases": key})):
        with open(os.path.join(out, name), "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(f"{len(cases)} cases -> {out}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reading", type=int, default=30)
    ap.add_argument("--advice", type=int, default=10)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    pool = candidates()
    reading = spread([c for c in pool if not c["advice"] and not c["intro"]], a.reading, rng)
    advice = spread([c for c in pool if c["advice"]], a.advice, rng)
    note = ("Modello e studente simulato non sono indicati. Per ogni controllo: no, in parte, sì, oppure «non pertinente» "
            "se la risposta non ne ha occasione. Servono a tarare il giudice automatico della griglia v3.")
    write_task("2026-12-07-qualita-pedagogica", "qualita-pedagogica-2026-12", "Qualità pedagogica delle risposte",
               f"{len(reading)} risposte dai passi di lettura del profilo. " + note, READING, reading, "p", a.seed)
    write_task("2026-12-07-consigli", "consigli-2026-12", "Qualità dei consigli",
               f"{len(advice)} risposte dal passo «Strategie e consigli». " + note, ADVICE, advice, "s", a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
