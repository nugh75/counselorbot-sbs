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

Verdict (`verdetto`, what the page shows first) per pair and per change:
  funziona        all criteria met with enough data (FEW_CHATS chats, FEW_PAIRS comparisons)
  non_funziona    at least one criterion failed with enough data
  in_misura       not enough data yet; `avanzamento` says how many blocks are done, pending and when they end
  fermata         the queue will not bring more data (the variant was discarded or skipped): `motivo` says why
A change is non_funziona if one complete pair fails, funziona if every pair works, fermata if every pair
stopped, otherwise in_misura. `esito` in esperimento.json (promossa | archiviata | in_prova) is the decision
taken on the verdict: promoted changes form the «base attuale» the next changes are measured against.

Fixes (`"tipo": "correzione"`): a deterministic defect, measured directly on the simulated replies instead of
twin chats. `metriche`: [{"nome", "difetto": one of DEFECTS, "strumenti": [...], "attivo_dal": ISO time the fixed
backend went live in the test instance, "obiettivo": max share after}]: share of bot replies with the defect in
the chats finished before and after `attivo_dal` (chat file time); funziona when the share after is within
the target on at least MIN_FIX_REPLIES replies.

Criteria types:
  bloccanti_max        dopo: share of bot turns with a blocker <= valore
  bloccanti_non_peggio dopo blocked share <= prima blocked share
  confronto_min        dopo wins >= valore of the direct comparisons with prima, on every dimension
  tempo_max            dopo median seconds per reply <= valore x prima
  difetto_ridotto      the named blocker is rarer after than before (share of bot turns)
"""
from __future__ import annotations

import collections
import datetime
import glob
import json
import os
import re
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
MIN_FIX_REPLIES = 40  # replies after a fix before its direct metric gives a verdict
QUEUE = os.path.join(L.AUDIT, "queue.json")
LOG = os.path.join(ROOT, ".convsim", "scheduled.log")
# Defects measured directly on the bot text, for fixes (same patterns as the simulator checks).
DOUBLED = re.compile(r"\*{0,2}([A-ZÀ-Ú][\wà-ù'’]+(?: [\wà-ù'’]+){0,4})\*{0,2} \(\1\)")
DEFECTS = {
    "nome_doppio": lambda t: bool(DOUBLED.search(t.get("content") or "")),
    "sigle_visibili": lambda t: bool((t.get("checks") or {}).get("visible_ids")),
    "ripiego": lambda t: bool((t.get("checks") or {}).get("canned_fallback")),
}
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


def queue_state() -> dict:
    """{model folder: {done, pending, stopped, note, last}} from the simulation queue, plus `_order` (pending ids
    in run order) and `_minutes` (median minutes between block starts, from the runner log)."""
    q = json.load(open(QUEUE)) if os.path.exists(QUEUE) else {"blocks": []}
    out = collections.defaultdict(lambda: {"done": 0, "pending": 0, "stopped": 0, "note": "", "last": None})
    order = []
    for b in q["blocks"]:
        folder = (b.get("out") or "").removeprefix("modelli/")
        row = out[folder]
        status = b.get("status")
        if status == "done":
            row["done"] += 1
        elif status in ("pending", "running"):
            row["pending"] += 1
            order.append(folder)
        else:
            row["stopped"] += 1
            row["note"] = b.get("note") or row["note"]
            row["last"] = b.get("updated") or row["last"]
    starts = []
    if os.path.exists(LOG):
        for line in open(LOG).read().splitlines()[-4000:]:
            if re.match(r"^\S+ block \S+ \(", line):
                starts.append(datetime.datetime.fromisoformat(line.split()[0]))
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(starts[-40:], starts[-39:])]
    out["_order"], out["_minutes"] = order, (statistics.median(gaps) if gaps else 15.0)
    return out


def progress(folder: str, queue: dict, now: datetime.datetime) -> dict:
    """Blocks of one variant: done, pending, stopped (with the reason), estimated end of its pending blocks."""
    row = queue.get(folder) or {"done": 0, "pending": 0, "stopped": 0, "note": "", "last": None}
    order = queue.get("_order") or []
    last = max((i for i, f in enumerate(order) if f == folder), default=None)
    end = (now + datetime.timedelta(minutes=(last + 1) * queue.get("_minutes", 15.0))).isoformat(timespec="minutes") if last is not None else None
    return {"fatti": row["done"], "in_coda": row["pending"], "fermati": row["stopped"],
            "motivo": row["note"] if row["pending"] == 0 and row["stopped"] else "", "fine_stimata": end}


def pair_verdict(row: dict) -> str:
    if row["superata"] is not None and not row["pochi_dati"]:
        return "funziona" if row["superata"] else "non_funziona"
    stopped = any(row["avanzamento"][k]["motivo"] for k in ("prima", "dopo"))
    return "fermata" if stopped else "in_misura"


def change_verdict(states: list[str]) -> str:
    if "non_funziona" in states:
        return "non_funziona"
    if states and all(s == "funziona" for s in states):
        return "funziona"
    if states and all(s in ("fermata", "funziona") for s in states) and "funziona" not in states:
        return "fermata"
    if states and all(s in ("fermata", "funziona") for s in states):
        return "funziona"
    return "in_misura"


def added_times() -> dict[str, datetime.datetime]:
    """{chat path: time of the commit that added it}. The file time is no use: the report step rewrites every
    chat after each block. Chats saved before `finished` existed are dated by their first commit."""
    import subprocess
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "--diff-filter=A", "--format=@%cI", "--name-only", "--",
                              os.path.relpath(os.path.join(L.AUDIT, "modelli"), ROOT)],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    times, current = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            current = datetime.datetime.fromisoformat(line[1:])
        elif line.strip() and current:
            times[os.path.join(ROOT, line.strip())] = current  # git log is newest first: the last one is the oldest
    return times


_ADDED: dict[str, datetime.datetime] | None = None


def chat_time(path: str, conv: dict) -> datetime.datetime:
    """When the chat finished: its `finished` field, else the commit that added it, else now (not committed yet)."""
    global _ADDED
    when = conv.get("finished")
    if when:
        return datetime.datetime.fromisoformat(when)
    if _ADDED is None:
        _ADDED = added_times()
    return _ADDED.get(os.path.abspath(path)) or datetime.datetime.now().astimezone()


def fix_metrics(spec: dict) -> list[dict]:
    """Direct before/after share of bot replies with a defect, split at `attivo_dal`."""
    rows = []
    paths = sorted(glob.glob(os.path.join(L.AUDIT, "modelli", "*", "*.json")))
    chats = [(p, json.load(open(p))) for p in paths]
    for m in spec.get("metriche", []):
        since = datetime.datetime.fromisoformat(m["attivo_dal"]) if m.get("attivo_dal") else None
        found = DEFECTS[m["difetto"]]
        counts = {"prima": [0, 0], "dopo": [0, 0]}
        for path, conv in chats:
            if m.get("strumenti") and (conv.get("instrument") or "").upper() not in {x.upper() for x in m["strumenti"]}:
                continue
            side = "dopo" if since and chat_time(path, conv) >= since else "prima"
            for t in conv["transcript"]:
                if t["role"] == "assistant" and (t.get("content") or "").strip():
                    counts[side][1] += 1
                    counts[side][0] += found(t)
        share = lambda c: round(c[0] / c[1], 4) if c[1] else None
        before, after = share(counts["prima"]), share(counts["dopo"])
        goal = m.get("obiettivo", 0.0)
        state = ("in_misura" if counts["dopo"][1] < MIN_FIX_REPLIES
                 else "funziona" if after is not None and after <= goal else "non_funziona")
        rows.append({**m, "prima": before, "dopo": after, "risposte_prima": counts["prima"][1],
                     "risposte_dopo": counts["dopo"][1], "verdetto": state})
    return rows


def measure(spec: dict, pairs: list, queue: dict | None = None, now: datetime.datetime | None = None) -> dict:
    queue = queue if queue is not None else queue_state()
    now = now or datetime.datetime.now().astimezone()
    if spec.get("tipo") == "correzione":
        metrics = fix_metrics(spec)
        warnings = card_warnings(spec)
        return {**spec, "coppie": [], "metriche": metrics, "avvisi": warnings,
                "verdetto": change_verdict([m["verdetto"] for m in metrics])}
    rows = []
    for pair in spec["coppie"]:
        before, after = conversations(pair["prima"]), conversations(pair["dopo"])
        common = set(before) & set(after)
        b, a = side(before, common), side(after, common)
        h2h = direct(pair["prima"], pair["dopo"], pairs)
        checks = [check(c, b, a, h2h) for c in spec["criteri"]]
        verdict = None if any(c["superato"] is None for c in checks) else all(c["superato"] for c in checks)
        few = len(common) < FEW_CHATS or min(h2h[d]["n"] for d in DIMS) < FEW_PAIRS
        row = {**pair, "chat": len(common), "pochi_dati": few, "strumenti": sorted({n.split("-")[0].upper() for n in common}),
               "valori_prima": b, "valori_dopo": a, "confronto": h2h, "criteri": checks, "superata": verdict,
               "avanzamento": {"prima": progress(pair["prima"], queue, now), "dopo": progress(pair["dopo"], queue, now)}}
        row["verdetto"] = pair_verdict(row)
        rows.append(row)
    warnings = card_warnings(spec)
    for warning in warnings:
        print(f"{spec.get('id')}: {warning}", file=sys.stderr)
    return {**{k: v for k, v in spec.items() if k != "coppie"}, "coppie": rows, "avvisi": warnings,
            "verdetto": change_verdict([r["verdetto"] for r in rows])}


def main() -> int:
    specs = []
    for path in sorted(glob.glob(os.path.join(EXPERIMENTS, "*", "esperimento.json"))):
        spec = json.load(open(path))
        spec["cartella"] = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "docs/audit"))
        specs.append(spec)
    pairs = L.cached_pairs(JUDGE)
    queue, now = queue_state(), datetime.datetime.now().astimezone()
    me = open(os.path.abspath(__file__)).read()
    order = queue.get("_order") or []
    doc = {
        "versione_domande": L.VERSION,
        "giudice": JUDGE,
        "aggiornato": now.isoformat(timespec="minutes"),
        "minuti_per_blocco": round(queue.get("_minutes", 15.0)),
        "blocchi_in_coda": len(order),
        "modifiche": sorted((measure(s, pairs, queue, now) for s in specs), key=lambda e: e["data"], reverse=True),
        "meta": [{"label": "experiment_rows.py", "value": me, "type": "code", "lang": "python"}],
    }
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(EXPERIMENTS, "modifiche.json")
    with open(out, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
