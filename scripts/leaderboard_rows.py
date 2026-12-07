#!/usr/bin/env python3
"""Turn decisioni/classifica.json into the rows the leaderboard page reads.

Usage: python3 scripts/leaderboard_rows.py [out.json]
Writes {rows, meta}: one row per model folder (model + reasoning + lettura variant),
with its own code in meta so readers can check how each number is worked out.
Each row also carries what the counselor replies cost, read from the logs of the simulated chats
(modelli/<folder>/*.json): tokens per reply and, for API models, dollars.
"""
import glob
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs/audit/conversazioni-simulate/decisioni/classifica.json")
CHATS = os.path.join(ROOT, "docs/audit/conversazioni-simulate/modelli")
CHARS_PER_TOKEN = 4  # local models report no output tokens: visible text / 4 is the estimate
PAIR = ("listen", "clarity", "autonomy")
UNRELIABLE = 0.20  # share of bot turns with a blocking defect above which a model is flagged
QUEUE = os.path.join(ROOT, "docs/audit/conversazioni-simulate/queue.json")
# Rounds («giri»): one version of code and prompts, run on the same situations by every model variant.
# A folder «<variant>-x-<giro>» belongs to that round; folders without -x- are round v1; other -x- folders
# are the twins of an experiment (Ricerca → Modifiche) and belong to no round.
GIRI = {
    "v2": {"titolo": "Giro v2", "data": "2026-12-07",
           "descrizione": "Dopo le correzioni delle risposte rotte (PR #1147): solo modelli locali, le stesse 18 situazioni "
                          "(QSA, QPCS, QAP × 6 studenti simulati) per ogni variante."},
    "v1": {"titolo": "Giro v1", "data": "2026-12-06",
           "descrizione": "Codice precedente alle correzioni; modelli locali e API, strumenti e situazioni non uguali per tutti."},
}


def giro(prova: str | None) -> str | None:
    return "v1" if not prova else prova if prova in GIRI else None


def progress() -> dict:
    """Per round and variant folder: blocks done and planned in the queue (skipped blocks are not planned)."""
    try:
        blocks = json.load(open(QUEUE))["blocks"]
    except (OSError, ValueError, KeyError):
        return {}
    out: dict = {}
    for b in blocks:
        folder = os.path.basename(b.get("out", ""))
        g = folder.split("-x-", 1)[1] if "-x-" in folder else None
        if g not in GIRI or b.get("status") == "skipped":
            continue
        cell = out.setdefault(g, {}).setdefault(folder, {"fatti": 0, "previsti": 0})
        cell["previsti"] += 1
        cell["fatti"] += b.get("status") == "done"
    return out


def wilson(p: float | None, n: int, z: float = 1.96) -> tuple[float | None, float | None]:
    """95% Wilson interval of a share p observed on n comparisons."""
    if p is None or not n:
        return None, None
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)


def net(m: dict) -> float | None:
    won = [m["pairwise_net"][d]["won"] for d in PAIR if d in m.get("pairwise_net", {})]
    return round(sum(won) / len(won), 4) if won else None


def pairs(m: dict, field: str) -> int:
    return min((v["n"] for d, v in (m.get(field) or {}).items() if d in PAIR), default=0)


def costs(folder: str, instrument: str | None = None) -> dict:
    """Tokens and dollars of the counselor replies of a model folder (one log per reply).

    Input tokens are the backend's estimate of the prompt it sent (context_budget); output tokens are
    the provider's count for API models (reasoning included) and visible text / 4 for local models,
    which report none. Dollars come from the provider (cost_usd), so local models have none.
    """
    tin, measured, guessed, reasoning, dollars, chats = [], [], [], [], [], 0
    for path in sorted(glob.glob(os.path.join(CHATS, folder, "*.json"))):
        chat = json.load(open(path))
        if instrument and chat.get("instrument") != instrument:
            continue
        chats += 1
        replies = [t for t in chat.get("transcript", []) if t.get("role") == "assistant"]
        for n, log in enumerate(chat.get("logs") or []):
            attempts = log.get("attempts") or [{}]
            budget = attempts[0].get("context_budget") or {}
            done = next((a for a in attempts if a.get("status") == "succeeded"), attempts[-1])
            completion = done.get("completion") or {}
            if isinstance(budget.get("input_tokens"), (int, float)):
                tin.append(budget["input_tokens"])
            if isinstance(completion.get("completion_tokens"), (int, float)):
                measured.append(completion["completion_tokens"])
                reasoning.append(completion.get("reasoning_tokens") or 0)
            elif n < len(replies):
                guessed.append(len(replies[n].get("content") or "") / CHARS_PER_TOKEN)
            if isinstance(log.get("cost_usd"), (int, float)):
                dollars.append(log["cost_usd"])
    med = lambda xs: round(statistics.median(xs)) if xs else None  # noqa: E731
    paid = bool(dollars) and sum(dollars) > 0
    # One source per model, never a mix: provider counts when most replies have them, else the estimate.
    use_measured = len(measured) >= len(guessed) and bool(measured)
    return {
        "token_ingresso": med(tin),
        "token_uscita": med(measured if use_measured else guessed),
        "token_ragionamento": med(reasoning) if use_measured else None,
        "token_uscita_stimati": not use_measured,
        "costo_risposta": round(sum(dollars) / len(dollars), 5) if paid else None,
        "costo_chat": round(sum(dollars) / chats, 4) if paid and chats else None,
        "costo_totale": round(sum(dollars), 4) if paid else None,
    }


def rows(data: dict, instrument: str | None = None) -> list[dict]:
    out = []
    for m in data["models"]:
        won = [m["pairwise"][d]["won"] for d in PAIR if d in m["pairwise"]]
        variant = ("senza ragionamento" if m["reasoning"] == "off" else "con ragionamento") + (" + lettura" if m["lettura"] else "")
        variant += f" · prova «{m['prova']}»" if m.get("prova") else ""
        out.append({
            "variante": f"{m['model']} · {variant}",
            "cartella": m["folder"],
            "giro": giro(m.get("prova")),
            "modello": m["model"],
            "ragionamento": m["reasoning"],
            "lettura": "sì" if m["lettura"] else "no",
            "chat": m["chats"],
            "turni_bot": m["turns"],
            "vince_media": round(sum(won) / len(won), 4) if won else None,
            # 95% intervals (Wilson; n = comparisons, the three dimensions of one comparison are not independent).
            "vince_media_min": wilson(sum(won) / len(won) if won else None, pairs(m, "pairwise"))[0],
            "vince_media_max": wilson(sum(won) / len(won) if won else None, pairs(m, "pairwise"))[1],
            "vince_netto_min": wilson(net(m), pairs(m, "pairwise_net"))[0],
            "vince_netto_max": wilson(net(m), pairs(m, "pairwise_net"))[1],
            # Bradley-Terry: P(beating an average model), opponents taken into account; bootstrap interval.
            "forza": (m.get("strength") or {}).get("p"),
            "forza_min": (m.get("strength") or {}).get("low"),
            "forza_max": (m.get("strength") or {}).get("high"),
            # Absolute score 0-100: grid mean of every reply, a broken reply counts 0. Depends only on the
            # model's own replies, so it does not move when other models are added; interval by bootstrap over chats.
            "assoluto": (m.get("absolute") or {}).get("p"),
            "assoluto_min": (m.get("absolute") or {}).get("low"),
            "assoluto_max": (m.get("absolute") or {}).get("high"),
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
            # Share of replies by their worst blocker (label_decisions.SEVERITY); they add up to «bloccanti».
            **{f"rotte_{s}": round(v, 4) for s, v in (m.get("severity") or {}).items()},
            "secondi_risposta": round(m["seconds_median"], 1) if m["seconds_median"] else None,
            **costs(m["folder"], instrument),
        })
    return sorted(out, key=lambda r: -(r["forza"] if r["forza"] is not None else r["vince_media"] or 0))


def main() -> int:
    data = json.load(open(SRC))
    me = open(os.path.abspath(__file__)).read()
    # Per instrument: same rows, comparisons only between replies to that instrument.
    by_instrument = {ins: rows({"models": models}, ins) for ins, models in (data.get("by_instrument") or {}).items()}
    done = progress()
    giri = [{"id": g, **info, "avanzamento": done.get(g, {})} for g, info in GIRI.items()]
    doc = {"rows": rows(data), "strumenti": by_instrument, "giri": giri, "meta": [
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
