#!/usr/bin/env python3
"""Before/after numbers of each change to the counselor (the «Modifiche» research page).

Usage: python3 scripts/experiment_rows.py [out.json]

Each change is described, before the test, in docs/audit/esperimenti/<id>/esperimento.json: what changes,
the pairs of model folders (`prima` = as it was, `dopo` = with the change) and the success criteria. This
script measures every pair with the same ruler as the leaderboard (labelled blockers, judge answers cached in
coppie.json, decision-model question version), only on the conversations both folders have (same instrument
and persona), and writes esperimenti/modifiche.json. No model is called.

Each esperimento.json also carries a `scheda`, the plain-words card shown above the numbers: problema_breve,
problema, passi, invariato, dove, attese {meglio, rischi}, prima, dopo, esempio, decisione. A change whose card
misses one of SCHEDA_REQUIRED is still measured, but gets `avvisi` and a warning on stderr.

Criteria types:
  bloccanti_max        dopo: share of bot turns with a blocker <= valore
  bloccanti_non_peggio dopo blocked share <= prima blocked share
  confronto_min        dopo wins >= valore of the direct comparisons with prima, on every dimension
  tempo_max            dopo median seconds per reply <= valore x prima
  difetto_ridotto      the named blocker is rarer after than before (share of bot turns)
"""
from __future__ import annotations

import collections
import glob
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_decisions as L  # noqa: E402
from leaderboard_rows import wilson  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPERIMENTS = os.path.join(ROOT, "docs/audit/esperimenti")
JUDGE = "d1"
DIMS = ("listen", "clarity", "autonomy")
FEW_CHATS, FEW_PAIRS = 5, 20  # below either, a verdict is shown as «pochi dati»
SCHEDA_REQUIRED = ("problema_breve", "problema", "passi", "attese", "prima", "dopo")


def conversations(folder: str) -> dict[str, tuple[dict, dict]]:
    """{file name: (transcript, labelled)} of a model folder, labelled ones only."""
    out = {}
    for path in sorted(glob.glob(os.path.join(L.AUDIT, "modelli", folder, "*.json"))):
        name = os.path.basename(path)
        labelled = os.path.join(L.OUT, folder, name)
        if os.path.exists(labelled):
            out[name] = (json.load(open(path)), json.load(open(labelled)))
    return out


def side(convs: dict, names: set[str]) -> dict:
    turns = [t for n in names for t in convs[n][1]["turns"] if t.get("role") == "assistant" and not t.get("rete")]
    secs = [t["seconds"] for n in names for t in convs[n][0]["transcript"] if t["role"] == "assistant" and t.get("seconds")]
    counts = collections.Counter(b for t in turns for b in set(t.get("blockers") or []))
    n = len(turns)
    blocked = sum(1 for t in turns if t.get("blockers")) / n if n else None
    low, high = wilson(blocked, n)
    return {
        "turni": n,
        "bloccanti": round(blocked, 4) if blocked is not None else None,
        "bloccanti_min": low,
        "bloccanti_max": high,
        "difetti": {k: round(v / n, 4) for k, v in counts.most_common()} if n else {},
        "secondi": round(statistics.median(secs), 1) if secs else None,
    }


def direct(before: str, after: str, pairs: list[tuple[str, str, dict]]) -> dict:
    """Share of direct comparisons won by `after` against `before`, per dimension (ties count half)."""
    won = {d: [0.0, 0] for d in DIMS}
    for a, b, p in pairs:
        if {a, b} != {before, after}:
            continue
        for d in DIMS:
            pa = p[d]
            w = 1.0 if pa > 0.5 else 0.0 if pa < 0.5 else 0.5
            won[d][0] += w if a == after else 1 - w
            won[d][1] += 1
    out = {}
    for d, (w, n) in won.items():
        share = w / n if n else None
        low, high = wilson(share, n)
        out[d] = {"vinti": round(share, 4) if share is not None else None, "min": low, "max": high, "n": n}
    return out


def check(criterion: dict, before: dict, after: dict, h2h: dict) -> dict:
    kind, value = criterion["tipo"], criterion.get("valore")
    ok, detail = None, ""
    if kind == "bloccanti_max" and after["bloccanti"] is not None:
        ok, detail = after["bloccanti"] <= value, f"{after['bloccanti']:.0%}"
    elif kind == "bloccanti_non_peggio" and None not in (after["bloccanti"], before["bloccanti"]):
        ok, detail = after["bloccanti"] <= before["bloccanti"], f"{before['bloccanti']:.0%} → {after['bloccanti']:.0%}"
    elif kind == "confronto_min":
        shares = [h2h[d]["vinti"] for d in DIMS]
        if None not in shares:
            ok, detail = all(s >= value for s in shares), " · ".join(f"{s:.0%}" for s in shares)
    elif kind == "tempo_max" and before["secondi"] and after["secondi"]:
        ratio = after["secondi"] / before["secondi"]
        ok, detail = ratio <= value, f"×{ratio:.2f}"
    elif kind == "difetto_ridotto":
        name = criterion["difetto"]
        b, a = before["difetti"].get(name, 0.0), after["difetti"].get(name, 0.0)
        ok, detail = a < b or (a == b == 0), f"{b:.0%} → {a:.0%}"
    return {**criterion, "superato": ok, "valore_misurato": detail}


def card_warnings(spec: dict) -> list[str]:
    """Missing fields of the plain-words card: without them nobody remembers, days later, what was changed."""
    card = spec.get("scheda") if isinstance(spec.get("scheda"), dict) else {}
    return [f"scheda senza «{key}»" for key in SCHEDA_REQUIRED if not card.get(key)]


def measure(spec: dict, pairs: list) -> dict:
    rows = []
    for pair in spec["coppie"]:
        before, after = conversations(pair["prima"]), conversations(pair["dopo"])
        common = set(before) & set(after)
        b, a = side(before, common), side(after, common)
        h2h = direct(pair["prima"], pair["dopo"], pairs)
        checks = [check(c, b, a, h2h) for c in spec["criteri"]]
        verdict = None if any(c["superato"] is None for c in checks) else all(c["superato"] for c in checks)
        few = len(common) < FEW_CHATS or min(h2h[d]["n"] for d in DIMS) < FEW_PAIRS
        rows.append({**pair, "chat": len(common), "pochi_dati": few, "strumenti": sorted({n.split("-")[0].upper() for n in common}),
                     "valori_prima": b, "valori_dopo": a, "confronto": h2h, "criteri": checks, "superata": verdict})
    warnings = card_warnings(spec)
    for warning in warnings:
        print(f"{spec.get('id')}: {warning}", file=sys.stderr)
    return {**{k: v for k, v in spec.items() if k != "coppie"}, "coppie": rows, "avvisi": warnings}


def main() -> int:
    specs = []
    for path in sorted(glob.glob(os.path.join(EXPERIMENTS, "*", "esperimento.json"))):
        spec = json.load(open(path))
        spec["cartella"] = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "docs/audit"))
        specs.append(spec)
    pairs = L.cached_pairs(JUDGE)
    me = open(os.path.abspath(__file__)).read()
    doc = {
        "versione_domande": L.VERSION,
        "giudice": JUDGE,
        "modifiche": sorted((measure(s, pairs) for s in specs), key=lambda e: e["data"], reverse=True),
        "meta": [{"label": "experiment_rows.py", "value": me, "type": "code", "lang": "python"}],
    }
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(EXPERIMENTS, "modifiche.json")
    with open(out, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
