#!/usr/bin/env python3
"""Turn decisioni/classifica.json into the rows the leaderboard page reads.

Usage: python3 scripts/leaderboard_rows.py [out.json]
Writes {rows, meta}: one row per model folder (model + reasoning + lettura variant),
with its own code in meta so readers can check how each number is worked out.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs/audit/conversazioni-simulate/decisioni/classifica.json")
PAIR = ("listen", "clarity", "autonomy")
UNRELIABLE = 0.20  # share of bot turns with a blocking defect above which a model is flagged


def net(m: dict) -> float | None:
    won = [m["pairwise_net"][d]["won"] for d in PAIR if d in m.get("pairwise_net", {})]
    return round(sum(won) / len(won), 4) if won else None


def rows(data: dict) -> list[dict]:
    out = []
    for m in data["models"]:
        won = [m["pairwise"][d]["won"] for d in PAIR if d in m["pairwise"]]
        variant = ("senza ragionamento" if m["reasoning"] == "off" else "con ragionamento") + (" + lettura" if m["lettura"] else "")
        out.append({
            "variante": f"{m['model']} · {variant}",
            "modello": m["model"],
            "ragionamento": m["reasoning"],
            "lettura": "sì" if m["lettura"] else "no",
            "chat": m["chats"],
            "turni_bot": m["turns"],
            "vince_media": round(sum(won) / len(won), 4) if won else None,
            # Same comparisons, but a broken first reply counts as a loss (both broken: tie).
            "vince_netto": net(m),
            "vince_ascolto": round(m["pairwise"].get("listen", {}).get("won", 0), 4) if "listen" in m["pairwise"] else None,
            "vince_chiarezza": round(m["pairwise"]["clarity"]["won"], 4) if "clarity" in m["pairwise"] else None,
            "vince_autonomia": round(m["pairwise"]["autonomy"]["won"], 4) if "autonomy" in m["pairwise"] else None,
            "confronti": min((m["pairwise"][d]["n"] for d in PAIR if d in m["pairwise"]), default=0),
            "media_griglia": round(m["overall"], 3) if m["overall"] is not None else None,
            "ascolto": round(m["scores"].get("ascolto", 0), 3),
            "chiarezza": round(m["scores"].get("chiarezza", 0), 3),
            "autonomia": round(m["scores"].get("autonomia", 0), 3),
            "lode": round(m["scores"].get("lode", 0), 3),
            "bloccanti": round(m["blocked"], 4),
            "affidabile": "no" if m["blocked"] > UNRELIABLE else "sì",
            "secondi_risposta": round(m["seconds_median"], 1) if m["seconds_median"] else None,
        })
    return sorted(out, key=lambda r: -(r["vince_media"] or 0))


def main() -> int:
    data = json.load(open(SRC))
    me = open(os.path.abspath(__file__)).read()
    # Per instrument: same rows, comparisons only between replies to that instrument.
    by_instrument = {ins: rows({"models": models}) for ins, models in (data.get("by_instrument") or {}).items()}
    doc = {"rows": rows(data), "strumenti": by_instrument, "meta": [
        {"label": "leaderboard_rows.py", "value": me, "type": "code", "lang": "python"},
        {"label": "Input", "value": "docs/audit/conversazioni-simulate/decisioni/classifica.json"},
        {"label": "Generato", "value": data["generated"]},
        {"label": "Domande decision model", "value": data["version"]},
    ] + ([{"label": "Controllo lunghezza", "value": json.dumps(data["length_check"], ensure_ascii=False)}] if data.get("length_check") else [])}
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(SRC), "classifica-righe.json")
    with open(out, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
