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
  in_misura       not enough data yet; `avanzamento` says how many blocks are done and pending
  fermata         the queue will not bring more data (the variant was discarded or skipped): `motivo` says why
  parziale        some planned pairs work and the rest stopped (`fermata`), without failing
A change is non_funziona if one complete pair fails, funziona if every pair works, fermata if every pair
stopped, parziale if some pairs work and the rest stopped, otherwise in_misura. `esito` in esperimento.json
(promossa | archiviata | da_ripetere | in_prova) is the decision taken on the verdict: promoted changes form the
«base attuale» the next changes are measured against.

Verdict only when the blocks are finished: while any queue block of the change's folders (prima and dopo of
every pair) is pending, running or on hold, `verdetto` is null and `risultato_provvisorio` holds what the
verdict would be now. `blocchi_fatti` / `blocchi_totali` count the done and done + waiting blocks of those
folders. A change with no waiting block (older changes too) gets its verdict as before.

End estimate, the only one the site shows (it never computes its own): `fine_prevista` {da, a} for the whole
queue (top level) and for each change with waiting blocks (its last waiting block). The range is q1..q3 of the
last CYCLES block cycles (start to start in the runner log, post-work and pauses included) times the blocks
ahead, plus what is left of the cycle in progress (q1/q3 minus the minutes already spent). Below MIN_CYCLES
measured cycles, or with nothing waiting, it is null. `dati_del` is when the last block finished (the data
shown), `prossimo_aggiornamento` when the cycle in progress should end (null when the runner is idle).

Stage (`fase`), one per change, computed and never written by hand:
  in_coda        no block done yet
  in_misura      some blocks still pending or running
  misurata       blocks finished, esito still in_prova: the decision is missing
  decisa         esito.stato is promossa, archiviata or da_ripetere
  in_produzione  esito.produzione is set
The hand-written `stato` and `scheda.decisione.stato` are not copied to modifiche.json.

Fixes (`"tipo": "correzione"`): a deterministic defect, measured directly on the simulated replies instead of
twin chats. `metriche`: [{"nome", "difetto": one of DEFECTS, "strumenti": [...], "attivo_dal": ISO time the fixed
backend went live in the test instance, "obiettivo": max share after}]: share of bot replies with the defect in
the chats finished before and after `attivo_dal` (chat file time); funziona when the share after is within
the target on at least MIN_FIX_REPLIES replies.

Criteria types:
  bloccanti_max        dopo: share of bot turns with a blocker <= valore
  bloccanti_non_peggio dopo total and serious (`rotte_grave`) shares stay within prima's 95% Wilson upper bound
  confronto_min        dopo wins >= valore of the direct comparisons with prima, on every dimension
  tempo_max            dopo median seconds per reply <= valore x prima
  difetto_ridotto      the named blocker is rarer after than before (share of bot turns)
  quota_max            dopo: share of bot turns where the simulator check `controllo` (one of QUOTE) holds <= valore,
                       on the turns it applies to (the checks are recomputed from the saved transcripts)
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
import simulate_conversations as S  # noqa: E402
from leaderboard_rows import GIRI, ROUND_RE, giro, wilson  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SELF = os.path.dirname(os.path.abspath(__file__))
# Step id -> intro/exploration/advice, kept honest by
# backend/tests/test_step_kinds_map.py against backend.prompt_contract.step_kind.
# The script runs on the host (simulation cron) with the system python, so it
# must not import the backend (which pulls sqlalchemy).
with open(os.path.join(SELF, "step_kinds.json")) as _f:
    STEP_KINDS = json.load(_f)
EXPERIMENTS = os.path.join(ROOT, "docs/audit/esperimenti")
JUDGE = "d1"
DIMS = ("listen", "clarity", "autonomy")
FEW_CHATS, FEW_PAIRS = 5, 20  # below either, a verdict is shown as «pochi dati»
MIN_FIX_REPLIES = 40  # replies after a fix before its direct metric gives a verdict
QUEUE = os.path.join(L.AUDIT, "queue.json")
LOG = os.path.join(ROOT, ".convsim", "scheduled.log")
# End estimate: block cycles (start to start, post-work and pauses included) read from the runner log.
CYCLES, MIN_CYCLES = 40, 5  # last cycles used; below MIN_CYCLES no end time is given
STALE_CYCLES = 3  # a cycle never closed in the log is idle after this many q3
# Defects measured directly on the bot text, for fixes (same patterns as the simulator checks).
DOUBLED = re.compile(r"\*{0,2}([A-ZÀ-Ú][\wà-ù'’]+(?: [\wà-ù'’]+){0,4})\*{0,2} \(\1\)")
DEFECTS = {
    "nome_doppio": lambda t: bool(DOUBLED.search(t.get("content") or "")),
    "sigle_visibili": lambda t: bool((t.get("checks") or {}).get("visible_ids")),
    "ripiego": lambda t: bool((t.get("checks") or {}).get("canned_fallback")),
}


def _exploration_reply(t: dict) -> bool:
    """Non-opening turn of an `exploration` step, where `no_follow_up` acts (#1188).

    The step kind comes from scripts/step_kinds.json (same rule as
    backend.prompt_contract.step_kind: intro = welcome step or *-patto, advice =
    the registry's `strategies` rule, otherwise exploration). A step missing from
    the map counts as exploration, because custom steps explore.
    """
    return t.get("kind") != "opening" and STEP_KINDS.get(t.get("step"), "exploration") == "exploration"


# Direct shares of simulator checks (#1167): name -> (check, which bot turns count).
QUOTE = {
    "closing_question": ("closing_question", _exploration_reply),
    "hold_closing_question": ("closing_question", lambda t: t.get("hold")),
    "stage_announced": ("stage_announced", None),
    "missing_stage_content": ("missing_stage_content", None),
}
SCHEDA_REQUIRED = ("problema_breve", "problema", "passi", "attese", "prima", "dopo")
DECIDED = ("promossa", "archiviata", "da_ripetere")
ESITI = ("in_prova", *DECIDED)


def conversations(folder: str) -> dict[str, tuple[dict, dict]]:
    """{file name: (transcript, labelled)} of a model folder, labelled ones only."""
    out = {}
    for path in sorted(glob.glob(os.path.join(L.AUDIT, "modelli", folder, "*.json"))):
        name = os.path.basename(path)
        labelled = os.path.join(L.OUT, folder, name)
        if os.path.exists(labelled):
            out[name] = (S.apply_checks(json.load(open(path))), json.load(open(labelled)))
    return out


def side(convs: dict, names: set[str]) -> dict:
    ordered = sorted(names)
    turns = [t for n in ordered for t in convs[n][1]["turns"] if t.get("role") == "assistant" and not t.get("rete")]
    secs = [t["seconds"] for n in ordered for t in convs[n][0]["transcript"] if t["role"] == "assistant" and t.get("seconds")]
    counts = collections.Counter(b for t in turns for b in set(t.get("blockers") or []))
    worst = collections.Counter(L.worst_severity(t.get("blockers") or []) for t in turns if t.get("blockers"))
    n = len(turns)
    blocked = sum(1 for t in turns if t.get("blockers")) / n if n else None
    low, high = wilson(blocked, n)
    abs_res = L.absolute_score([convs[name][1]["turns"] for name in ordered])
    return {
        "turni": n,
        "assoluto": abs_res["p"] if abs_res else None,
        "assoluto_min": abs_res["low"] if abs_res else None,
        "assoluto_max": abs_res["high"] if abs_res else None,
        "bloccanti": round(blocked, 4) if blocked is not None else None,
        "bloccanti_min": low,
        "bloccanti_max": high,
        **{f"rotte_{s}": (round(worst[s] / n, 4) if n else None) for s in L.SEVERITY_ORDER},
        "difetti": {k: round(v / n, 4) for k, v in counts.most_common()} if n else {},
        "secondi": round(statistics.median(secs), 1) if secs else None,
        "quote": quote_shares([convs[n][0] for n in ordered]),
    }


def quote_shares(transcripts: list[dict]) -> dict:
    """{name: {quota, n}} of each QUOTE check over the bot turns it applies to."""
    out = {}
    for name, (key, keep) in QUOTE.items():
        hits = [bool(t["checks"][key]) for c in transcripts for t in c.get("transcript", [])
                if t.get("role") == "assistant" and not t.get("error") and (t.get("checks") or {}).get(key) is not None
                and (keep is None or keep(t))]
        if hits:
            out[name] = {"quota": round(sum(hits) / len(hits), 4), "n": len(hits)}
    return out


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
        b_cap = before["bloccanti_max"] if before.get("bloccanti_max") is not None else before["bloccanti"]
        gb, ga = before.get("rotte_grave"), after.get("rotte_grave")
        if gb is not None and ga is not None:
            gb_cap = wilson(gb, before["turni"])[1] if before.get("turni") else gb
            grave_ok = ga <= (gb_cap if gb_cap is not None else gb)
            ok = after["bloccanti"] <= b_cap and grave_ok
            detail = f"{before['bloccanti']:.1%} → {after['bloccanti']:.1%} (gravi {gb:.1%} → {ga:.1%})"
        else:
            ok = after["bloccanti"] <= b_cap
            detail = f"{before['bloccanti']:.1%} → {after['bloccanti']:.1%}"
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
        ok, detail = a < b or (a == b == 0), f"{b:.1%} → {a:.1%}"
    elif kind == "quota_max" and criterion["controllo"] in (after.get("quote") or {}):
        b, a = (before.get("quote") or {}).get(criterion["controllo"]), after["quote"][criterion["controllo"]]
        ok = a["quota"] <= value
        detail = (f"{b['quota']:.0%} ({b['n']}) → " if b else "") + f"{a['quota']:.0%} ({a['n']})"
    return {**criterion, "superato": ok, "valore_misurato": detail}


def card_warnings(spec: dict) -> list[str]:
    """Missing fields of the plain-words card: without them nobody remembers, days later, what was changed."""
    card = spec.get("scheda") if isinstance(spec.get("scheda"), dict) else {}
    return [f"scheda senza «{key}»" for key in SCHEDA_REQUIRED if not card.get(key)]


def esito_warnings(spec: dict) -> list[str]:
    stato = (spec.get("esito") or {}).get("stato")
    return [f"esito.stato «{stato}» non ammesso ({' | '.join(ESITI)})"] if stato and stato not in ESITI else []


def without_manual_state(spec: dict) -> dict:
    """The spec minus the hand-written states (`stato`, `scheda.decisione.stato`): `fase` replaces them."""
    out = {k: v for k, v in spec.items() if k != "stato"}
    card = out.get("scheda")
    if isinstance(card, dict) and isinstance(card.get("decisione"), dict):
        out["scheda"] = {**card, "decisione": {k: v for k, v in card["decisione"].items() if k != "stato"}}
    return out


def change_blocks(spec: dict, queue: dict) -> tuple[int, int]:
    """(done, waiting) queue blocks of the change's folders; a folder shared by two pairs counts once."""
    folders = {p[k] for p in spec.get("coppie") or [] for k in ("prima", "dopo") if p.get(k)}
    rows = [queue[f] for f in sorted(folders) if f in queue]
    return sum(r["done"] for r in rows), sum(r["pending"] for r in rows)


def phase(esito: dict | None, started: bool, waiting: bool) -> str:
    esito = esito or {}
    if esito.get("produzione"):
        return "in_produzione"
    if esito.get("stato") in DECIDED:
        return "decisa"
    if not started:
        return "in_coda"
    return "in_misura" if waiting else "misurata"


def queue_state(queue_path: str | None = None, log_path: str | None = None, now: datetime.datetime | None = None) -> dict:
    """{model folder: {done, pending, stopped, note, last}} from the simulation queue, plus `_order` (pending ids
    in run order), `_running` (how many of them are running now), `_minutes` (median minutes between block
    starts, from the runner log), `_quartiles` (q1, median, q3 of those minutes; None below MIN_CYCLES) and
    `_elapsed` (minutes already spent by the block cycle in progress, None when the runner is idle)."""
    queue_path, log_path = queue_path or QUEUE, log_path or LOG
    q = json.load(open(queue_path)) if os.path.exists(queue_path) else {"blocks": []}
    out = collections.defaultdict(lambda: {"done": 0, "pending": 0, "stopped": 0, "note": "", "last": None})
    order, running = [], 0
    for b in q["blocks"]:
        folder = (b.get("out") or "").removeprefix("modelli/")
        row = out[folder]
        status = b.get("status")
        if status == "done":
            row["done"] += 1
        elif status in ("pending", "running", "hold"):  # «hold»: queued, waiting for a change to be applied
            row["pending"] += 1
            order.append(folder)
            running += status == "running"
        else:
            row["stopped"] += 1
            row["note"] = b.get("note") or row["note"]
            row["last"] = b.get("updated") or row["last"]
    starts, last_id, closed = [], None, False
    if os.path.exists(log_path):
        for line in open(log_path).read().splitlines()[-4000:]:
            start = re.match(r"^(\S+) block (\S+) \(", line)
            if start:
                starts.append(datetime.datetime.fromisoformat(start.group(1)))
                last_id, closed = start.group(2), False
            elif last_id and re.match(rf"^\S+ (committed {re.escape(last_id)}$|not on )", line):
                closed = True  # the cycle of the last started block is over (post-work included)
    recent = starts[-(CYCLES + 1):]
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(recent, recent[1:])]
    quartiles = tuple(statistics.quantiles(gaps, n=4, method="inclusive")) if len(gaps) >= MIN_CYCLES else None
    elapsed = None
    if starts and (running or not closed):
        now = now or datetime.datetime.now().astimezone()
        elapsed = max((now - starts[-1]).total_seconds() / 60, 0.0)
        # A cycle never closed in the log (nothing to commit, runner killed) stops counting after a long while.
        if not running and quartiles and elapsed > STALE_CYCLES * quartiles[2]:
            elapsed = None
    out["_order"], out["_running"] = order, running
    out["_minutes"] = statistics.median(gaps) if gaps else 15.0
    out["_quartiles"], out["_elapsed"] = quartiles, elapsed
    return out


def _remaining(queue: dict) -> tuple[float, float] | None:
    """(low, high) minutes left to the cycle in progress: q1 and q3 of a cycle minus the time already spent.
    A cycle already longer than q3 may end any moment, within one more interquartile range."""
    q, elapsed = queue.get("_quartiles"), queue.get("_elapsed")
    if not q or elapsed is None:
        return None
    q1, _, q3 = q
    return max(q1 - elapsed, 0.0), max(q3 - elapsed, q3 - q1)


def end_window(ahead: int, queue: dict, now: datetime.datetime) -> dict | None:
    """Expected end {da, a} (ISO) of the cycle in progress plus `ahead` more blocks, from the quartiles of the
    last block cycles (pauses included). None when the cycles measured are too few or nothing is left."""
    q = queue.get("_quartiles")
    if not q:
        return None
    current = _remaining(queue)
    if ahead <= 0 and current is None:
        return None
    low, high = current or (0.0, 0.0)
    at = lambda minutes: (now + datetime.timedelta(minutes=minutes)).isoformat(timespec="minutes")
    return {"da": at(low + ahead * q[0]), "a": at(high + ahead * q[2])}


def folders_end(folders: set[str], queue: dict, now: datetime.datetime) -> dict | None:
    """Expected end of the last waiting block of `folders` (None if none is waiting)."""
    order = queue.get("_order") or []
    last = max((i for i, f in enumerate(order) if f in folders), default=None)
    if last is None:
        return None
    return end_window(last + 1 - queue.get("_running", 0), queue, now)


def estimate(queue: dict, now: datetime.datetime, last_done: str | None) -> dict:
    """The one end estimate of the whole queue, with the time of the data shown and of their next refresh."""
    current = _remaining(queue)
    nxt = (now + datetime.timedelta(minutes=sum(current) / 2)).isoformat(timespec="minutes") if current else None
    return {"fine_prevista": end_window(len(queue.get("_order") or []) - queue.get("_running", 0), queue, now),
            "dati_del": last_done or now.isoformat(timespec="minutes"), "prossimo_aggiornamento": nxt}


def progress(folder: str, queue: dict) -> dict:
    """Blocks of one variant: done, pending, stopped (with the reason)."""
    row = queue.get(folder) or {"done": 0, "pending": 0, "stopped": 0, "note": "", "last": None}
    return {"fatti": row["done"], "in_coda": row["pending"], "fermati": row["stopped"],
            "motivo": row["note"] if row["pending"] == 0 and row["stopped"] else ""}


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
    if states and all(s == "fermata" for s in states):
        return "fermata"
    if states and all(s in ("fermata", "funziona") for s in states):
        return "parziale"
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
    warnings = card_warnings(spec) + esito_warnings(spec)
    if spec.get("tipo") == "correzione":
        metrics = fix_metrics(spec)
        verdict = change_verdict([m["verdetto"] for m in metrics])
        started = any(m["risposte_dopo"] for m in metrics)
        return {**without_manual_state(spec), "coppie": [], "metriche": metrics, "avvisi": warnings,
                "verdetto": verdict, "fase": phase(spec.get("esito"), started, verdict == "in_misura")}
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
               "avanzamento": {"prima": progress(pair["prima"], queue), "dopo": progress(pair["dopo"], queue)}}
        row["verdetto"] = pair_verdict(row)
        rows.append(row)
    for warning in warnings:
        print(f"{spec.get('id')}: {warning}", file=sys.stderr)
    verdict = change_verdict([r["verdetto"] for r in rows])
    done, waiting = change_blocks(spec, queue)
    started = done > 0 or any(r["chat"] for r in rows)
    folders = {p[k] for p in spec["coppie"] for k in ("prima", "dopo") if p.get(k)}
    return {**{k: v for k, v in without_manual_state(spec).items() if k != "coppie"}, "coppie": rows, "avvisi": warnings,
            "verdetto": None if waiting else verdict, "risultato_provvisorio": verdict if waiting else None,
            "blocchi_fatti": done, "blocchi_totali": done + waiting, "fase": phase(spec.get("esito"), started, waiting > 0),
            "fine_prevista": folders_end(folders, queue, now) if waiting else None}


def runner_status(queue_path: str = QUEUE) -> dict:
    """Running block, last finished block and early-discarded variants from queue.json."""
    q = json.load(open(queue_path)) if os.path.exists(queue_path) else {"blocks": []}
    blocks = q.get("blocks") or []
    running = next((b for b in blocks if b.get("status") == "running"), None)
    done = [b for b in blocks if b.get("status") == "done" and b.get("updated")]
    last_done = max(done, key=lambda b: b.get("updated") or "") if done else None
    discarded_map: dict[str, dict] = {}
    for b in blocks:
        note = b.get("note") or ""
        if b.get("status") == "skipped" and "scarto precoce" in note:
            folder = os.path.basename(b.get("out") or "")
            slot = discarded_map.setdefault(folder, {
                "cartella": folder,
                "modello": b.get("model") or folder,
                "ragionamento": b.get("reasoning") or "on",
                "motivo": note,
                "blocchi": 0,
            })
            slot["blocchi"] += 1
    compact = lambda b: ({
        "id": b.get("id"),
        "model": b.get("model"),
        "reasoning": b.get("reasoning", "on"),
        "out": os.path.basename(b.get("out") or ""),
        "args": b.get("args") or [],
        "updated": b.get("updated") or "",
    } if b else None)
    return {
        "blocco_in_corso": compact(running),
        "ultimo_blocco": compact(last_done),
        "scartati": sorted(discarded_map.values(), key=lambda x: x["cartella"]),
    }


def _prova(folder: str) -> str | None:
    """Suffix after «-x-» in a folder name; None for the round v1 folders (no «-x-»)."""
    return folder.split("-x-", 1)[1] if "-x-" in folder else None


def _variant(folder: str) -> str:
    """Model variant shared across rounds: the folder name without its round suffix."""
    return folder.split("-x-", 1)[0] if "-x-" in folder else folder


def _round_title(g: str) -> str:
    return (GIRI.get(g) or {}).get("titolo") or f"Giro {g}"


def _round_date(g: str) -> str:
    return (GIRI.get(g) or {}).get("data") or ""


def _round_key(g: str) -> tuple[int, str]:
    match = ROUND_RE.match(g)
    return (int(match.group(0)[1:]) if match else 0, g)


def _round_folder(folders: list[str], g: str) -> str:
    """The folder that stands for a variant in a round: «-x-v3», or «-x-v4-base» when the round also has
    experiment twins («-x-v4-nofollowup», …) that would otherwise be counted twice."""
    def rank(folder: str) -> tuple[int, str]:
        prova = _prova(folder)
        if prova == g:
            return (0, folder)
        if prova == f"{g}-base":
            return (1, folder)
        return (2, folder)
    return min(folders, key=rank)


def _round_chats(folder_path: str) -> list[list[dict]]:
    return [json.load(open(os.path.join(folder_path, name)))["turns"]
            for name in sorted(os.listdir(folder_path)) if name.endswith(".json")]


def _paired(decisions_dir: str, prev: dict[str, str], cur: dict[str, str], prev_id: str, cur_id: str) -> tuple[list, list, list]:
    """Chats of the shared variants on the files both rounds have, and each variant's score in both rounds."""
    prev_chats: list[list[dict]] = []
    cur_chats: list[list[dict]] = []
    per_variant = []
    for variant in sorted(set(prev) & set(cur)):
        d_prev, d_cur = os.path.join(decisions_dir, prev[variant]), os.path.join(decisions_dir, cur[variant])
        common = sorted({f for f in os.listdir(d_prev) if f.endswith(".json")}
                        & {f for f in os.listdir(d_cur) if f.endswith(".json")})
        if not common:
            continue
        a = [json.load(open(os.path.join(d_prev, f)))["turns"] for f in common]
        b = [json.load(open(os.path.join(d_cur, f)))["turns"] for f in common]
        prev_chats.extend(a)
        cur_chats.extend(b)
        sa, sb = L.absolute_score(a), L.absolute_score(b)
        per_variant.append({"variante": variant, "chat_comuni": len(common),
                            "punteggi": {prev_id: sa["p"] if sa else None, cur_id: sb["p"] if sb else None}})
    return prev_chats, cur_chats, per_variant


def _modification_round(spec: dict, ordered: list[str]) -> str | None:
    """Round a change was tried in: its `giro`, else the «-x-vN» of its «after» folders, else the first round
    whose date is not before the change's date."""
    if spec.get("giro"):
        return spec["giro"]
    for pair in spec.get("coppie") or []:
        prova = _prova(pair.get("dopo") or "")
        found = giro(prova) if prova else None
        if found:
            return found
    date = spec.get("data") or ""
    if date:
        for g in ordered:
            round_date = _round_date(g)
            if round_date and round_date >= date:
                return g
    return None


def _modification_row(spec: dict) -> dict:
    return {"id": spec.get("id"), "titolo": spec.get("titolo"), "verdetto": spec.get("verdetto"),
            "risultato_provvisorio": spec.get("risultato_provvisorio"), "fase": spec.get("fase"),
            "esito": (spec.get("esito") or {}).get("stato")}


def storia_giri(specs: list[dict], decisions_dir: str = L.OUT) -> list[dict]:
    """Chronological progression across every round found in the folders, each step measured on the chats it
    shares with the previous round (the first one on those shared with the next), with the changes tried in it."""
    if not os.path.isdir(decisions_dir):
        return []
    folders = sorted(d for d in os.listdir(decisions_dir) if os.path.isdir(os.path.join(decisions_dir, d)))
    grouped: dict[str, dict[str, list[str]]] = {}
    for folder in folders:
        g = giro(_prova(folder))
        if g is None:
            continue
        grouped.setdefault(g, {}).setdefault(_variant(folder), []).append(folder)
    ordered = sorted(grouped, key=_round_key)
    canonical = {g: {variant: _round_folder(fs, g) for variant, fs in grouped[g].items()} for g in ordered}

    def summary(chats: list[list[dict]]) -> dict:
        bot = [t for ts in chats for t in ts if t.get("role") == "assistant" and not t.get("rete")]
        n = len(bot)
        abs_s = L.absolute_score(chats)
        blocked = round(sum(1 for t in bot if t.get("blockers")) / n, 4) if n else None
        grave = round(sum(1 for t in bot if L.worst_severity(t.get("blockers") or []) == "grave") / n, 4) if n else None
        return {
            "assoluto": abs_s["p"] if abs_s else None,
            "assoluto_min": abs_s["low"] if abs_s else None,
            "assoluto_max": abs_s["high"] if abs_s else None,
            "bloccanti": blocked,
            "rotte_grave": grave,
        }

    modifications: dict[str, list[dict]] = {}
    for spec in specs:
        g = _modification_round(spec, ordered)
        if g:
            modifications.setdefault(g, []).append(_modification_row(spec))

    steps = []
    for i, g in enumerate(ordered):
        per_variant = None
        if i > 0:
            prev_id = ordered[i - 1]
            _, chats, per_variant = _paired(decisions_dir, canonical[prev_id], canonical[g], prev_id, g)
        elif len(ordered) > 1:
            next_id = ordered[1]
            chats, _, per_variant = _paired(decisions_dir, canonical[g], canonical[next_id], g, next_id)
        else:
            chats = [turn for folder in canonical[g].values() for turn in _round_chats(os.path.join(decisions_dir, folder))]
        step = {"id": g, "titolo": _round_title(g), "data": _round_date(g), "chat_comuni": len(chats),
                "varianti_comuni": len(per_variant) if per_variant is not None else len(canonical[g]),
                "modifiche": modifications.get(g, []), **summary(chats)}
        if per_variant is not None:
            step["dettagli_varianti"] = per_variant
        steps.append(step)
    return steps


def self_test() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        dec = os.path.join(tmp, "decisioni")
        os.makedirs(os.path.join(dec, "g-off"), exist_ok=True)
        os.makedirs(os.path.join(dec, "g-off-x-v2"), exist_ok=True)
        json.dump({"turns": [{"role": "assistant", "grid": {"G1": 1.5}, "blockers": ["troncata"]}]}, open(os.path.join(dec, "g-off", "qsa-local-a.json"), "w"))
        json.dump({"turns": [{"role": "assistant", "grid": {"G1": 3}, "blockers": []}]}, open(os.path.join(dec, "g-off-x-v2", "qsa-local-a.json"), "w"))
        hist = storia_giri([{"id": "fix1", "titolo": "Fix", "pr": 1147, "data": "2026-12-07", "verdetto": "funziona",
                             "esito": {"stato": "promossa", "data": "2026-12-07"}}], decisions_dir=dec)
        assert len(hist) == 2 and hist[0]["assoluto"] == 0.0 and hist[1]["assoluto"] == 100.0, hist
        assert hist[1]["modifiche"] == [{"id": "fix1", "titolo": "Fix", "verdetto": "funziona", "risultato_provvisorio": None,
                                         "fase": None, "esito": "promossa"}], hist
        convs = {"a.json": ({"transcript": [{"role": "assistant", "seconds": 5.0}]}, {"turns": [{"role": "assistant", "grid": {"G1": 3}, "blockers": ["ID visibili"]}]})}
        s = side(convs, {"a.json"})
        assert s["assoluto"] == 0.0 and s["rotte_lieve"] == 1.0 and s["rotte_grave"] == 0.0, s
        b_side = {"turni": 216, "bloccanti": 0.0417, "bloccanti_max": wilson(9 / 216, 216)[1], "rotte_grave": 0.0324, "difetti": {}, "secondi": 10.0}
        a_noise = {"turni": 216, "bloccanti": 0.0463, "rotte_grave": 0.0185, "difetti": {}, "secondi": 10.0}
        a_total_spike = {"turni": 216, "bloccanti": 0.12, "rotte_grave": 0.0185, "difetti": {}, "secondi": 10.0}
        a_grave_spike = {"turni": 216, "bloccanti": 0.075, "rotte_grave": 0.075, "difetti": {}, "secondi": 10.0}
        assert check({"tipo": "bloccanti_non_peggio"}, b_side, a_noise, {})["superato"] is True
        assert check({"tipo": "bloccanti_non_peggio"}, b_side, a_total_spike, {})["superato"] is False
        assert check({"tipo": "bloccanti_non_peggio"}, b_side, a_grave_spike, {})["superato"] is False
        q = {"turni": 4, "bloccanti": 0.0, "difetti": {}, "secondi": 1.0}
        t = lambda kind, close, step=None: {"role": "assistant", "step": step, "kind": kind, "checks": {"closing_question": close}}
        before_q = {**q, "quote": quote_shares([{"transcript": [t("opening", True), t("reply", True), t("reply", True)]}])}
        after_q = {**q, "quote": quote_shares([{"transcript": [t("opening", True), t("reply", False), t("reply", True)]}])}
        assert before_q["quote"]["closing_question"] == {"quota": 1.0, "n": 2}, before_q
        spoken = quote_shares([{"transcript": [
            t("opening", True, "intro"),
            t("reply", True, "intro"),
            t("reply", True, "sl-strategies"),
            t("reply", True, "cognitive"),
            t("reply", False, "cognitive"),
            t("reply", True, "savickas-patto"),
        ]}])
        assert spoken["closing_question"] == {"quota": 0.5, "n": 2}, spoken
        crit = {"tipo": "quota_max", "controllo": "closing_question", "valore": 0.5}
        assert check(crit, before_q, after_q, {}) | {} == {**crit, "superato": True, "valore_misurato": "100% (2) → 50% (2)"}
        assert check({**crit, "valore": 0.2}, before_q, after_q, {})["superato"] is False
        assert check({**crit, "controllo": "stage_announced"}, before_q, after_q, {})["superato"] is None
        assert change_verdict(["funziona", "fermata"]) == "parziale"
        assert change_verdict(["fermata", "fermata"]) == "fermata"
        assert change_verdict(["funziona", "funziona"]) == "funziona"
        # Verdict only when the blocks are finished (#1207).
        chat = lambda blocked: ({"transcript": [{"role": "assistant", "seconds": 5.0}]},
                                {"turns": [{"role": "assistant", "grid": {"G1": 3}, "blockers": ["troncata"] if blocked else []}]})
        fake = {"base": {f"qsa-{i}.json": chat(False) for i in range(6)}, "new": {f"qsa-{i}.json": chat(True) for i in range(6)}}
        h2h = [("base", "new", {d: 0.5 for d in DIMS})] * FEW_PAIRS
        spec = {"id": "x", "data": "2026-12-11", "stato": "a mano", "scheda": {**{k: "x" for k in SCHEDA_REQUIRED}, "decisione": {"stato": "a mano", "testo": "t"}},
                "coppie": [{"etichetta": "m", "prima": "base", "dopo": "new"}], "criteri": [{"tipo": "bloccanti_max", "valore": 0.2}],
                "esito": {"stato": "in_prova", "produzione": None}}
        row = lambda done, pending: {"done": done, "pending": pending, "stopped": 0, "note": "", "last": None}
        now = datetime.datetime(2026, 12, 11, 12, 0)
        real = globals()["conversations"]
        globals()["conversations"] = lambda folder: fake.get(folder, {})
        try:
            running = measure(spec, h2h, {"base": row(16, 0), "new": row(7, 9), "_order": ["new"] * 9, "_minutes": 15.0}, now)
            finished = measure(spec, h2h, {"base": row(16, 0), "new": row(16, 0), "_order": [], "_minutes": 15.0}, now)
            old = measure(spec, h2h, {"_order": [], "_minutes": 15.0}, now)
            decided = measure({**spec, "esito": {"stato": "da_ripetere"}}, h2h, {"base": row(16, 0), "new": row(16, 0)}, now)
            live = measure({**spec, "esito": {"stato": "promossa", "produzione": "PR #1"}}, h2h, {}, now)
            queued = measure({**spec, "coppie": [{"etichetta": "m", "prima": "a", "dopo": "b"}]}, h2h,
                             {"a": row(0, 16), "b": row(0, 16)}, now)
        finally:
            globals()["conversations"] = real
        assert running["coppie"][0]["verdetto"] == "non_funziona", running["coppie"][0]
        assert (running["verdetto"], running["risultato_provvisorio"]) == (None, "non_funziona"), running
        assert (running["blocchi_fatti"], running["blocchi_totali"], running["fase"]) == (23, 32, "in_misura"), running
        assert (finished["verdetto"], finished["risultato_provvisorio"], finished["fase"]) == ("non_funziona", None, "misurata")
        assert (old["verdetto"], old["blocchi_totali"], old["fase"]) == ("non_funziona", 0, "misurata"), old
        assert (decided["fase"], decided["avvisi"]) == ("decisa", []), decided
        assert live["fase"] == "in_produzione", live
        assert (queued["fase"], queued["verdetto"], queued["blocchi_totali"]) == ("in_coda", None, 32), queued
        assert "stato" not in running and running["scheda"]["decisione"] == {"testo": "t"}, running
        assert spec["stato"] == "a mano" and spec["scheda"]["decisione"]["stato"] == "a mano"
        assert esito_warnings({"esito": {"stato": "forse"}}) and not esito_warnings({"esito": {"stato": "da_ripetere"}})
        assert "fine_prevista" not in running["coppie"][0]["avanzamento"]["dopo"] and running["fine_prevista"] is None
        # One end estimate (#1212): quartiles of the last cycles, minus the time spent by the cycle in progress.
        tz = datetime.timezone(datetime.timedelta(hours=1))
        now = datetime.datetime(2026, 12, 11, 12, 0, tzinfo=tz)
        qpath, lpath = os.path.join(tmp, "queue.json"), os.path.join(tmp, "scheduled.log")

        def runner(statuses: list[tuple[str, str]], gaps: list[float], since: float, tail: str = "") -> dict:
            json.dump({"blocks": [{"id": f"b{i}", "out": f"modelli/{out}", "status": st} for i, (out, st) in enumerate(statuses)]}, open(qpath, "w"))
            t, lines = now - datetime.timedelta(minutes=since + sum(gaps)), []
            for i, gap in enumerate([*gaps, None]):
                lines.append(f"{t.isoformat(timespec='seconds')} block c{i} (ollama, reasoning off): --only QSA")
                if gap is not None:
                    lines.append(f"{(t + datetime.timedelta(minutes=gap - 1)).isoformat(timespec='seconds')} committed c{i}")
                    t += datetime.timedelta(minutes=gap)
            open(lpath, "w").write("\n".join(lines) + (f"\n{tail}" if tail else "") + "\n")
            return queue_state(qpath, lpath, now)

        at = lambda m: (now + datetime.timedelta(minutes=m)).isoformat(timespec="minutes")
        gaps = [10, 12, 13, 14, 16] * 2  # q1 12, median 13, q3 14
        q = runner([("new", "running"), ("new", "pending"), ("new", "pending")], gaps, since=5)
        assert q["_quartiles"] == (12, 13, 14) and q["_elapsed"] == 5 and q["_running"] == 1, dict(q)
        est = estimate(q, now, "2026-12-11T11:53:00+01:00")
        assert est == {"fine_prevista": {"da": at(7 + 2 * 12), "a": at(9 + 2 * 14)},
                       "dati_del": "2026-12-11T11:53:00+01:00", "prossimo_aggiornamento": at(8)}, est
        assert folders_end({"new"}, q, now) == est["fine_prevista"] and folders_end({"other"}, q, now) is None
        # Block running for longer than the median (and q3): it may end any moment, within one more IQR.
        q = runner([("new", "running"), ("new", "pending"), ("new", "pending")], gaps, since=20)
        est = estimate(q, now, None)
        assert est["fine_prevista"] == {"da": at(2 * 12), "a": at(2 + 2 * 14)} and est["prossimo_aggiornamento"] == at(1), est
        assert est["dati_del"] == now.isoformat(timespec="minutes"), est
        # Post-work: the block is done but its cycle is not closed in the log yet.
        q = runner([("new", "done"), ("new", "pending")], gaps, since=8)
        assert q["_elapsed"] == 8 and estimate(q, now, None)["fine_prevista"] == {"da": at(4 + 12), "a": at(6 + 14)}
        # Empty queue, runner idle: nothing shown.
        q = runner([("new", "done")], gaps, since=30, tail=f"{(now - datetime.timedelta(minutes=29)).isoformat()} committed c10")
        assert q["_elapsed"] is None and estimate(q, now, None)["fine_prevista"] is None, dict(q)
        assert estimate(q, now, None)["prossimo_aggiornamento"] is None
        # Runner idle with blocks waiting (paused): no cycle to subtract, the window starts now.
        q = runner([("new", "pending")], gaps, since=300)
        assert q["_elapsed"] is None and estimate(q, now, None)["fine_prevista"] == {"da": at(12), "a": at(14)}, dict(q)
        # Few cycles measured: no estimate, for the queue and for the change.
        q = runner([("new", "running"), ("new", "pending")], [13, 13, 13], since=5)
        assert q["_quartiles"] is None and estimate(q, now, None)["fine_prevista"] is None
        globals()["conversations"] = lambda folder: fake.get(folder, {})
        try:
            few = measure(spec, h2h, q, now)
            q = runner([("base", "done"), ("new", "running"), ("new", "pending"), ("other", "pending")], gaps, since=5)
            timed = measure(spec, h2h, q, now)
        finally:
            globals()["conversations"] = real
        assert few["fine_prevista"] is None and few["verdetto"] is None, few
        assert timed["fine_prevista"] == {"da": at(7 + 12), "a": at(9 + 14)}, timed["fine_prevista"]
        assert (timed["verdetto"], timed["risultato_provvisorio"], timed["fase"]) == (None, "non_funziona", "in_misura"), timed
    print("self-test ok")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    specs = []
    for path in sorted(glob.glob(os.path.join(EXPERIMENTS, "*", "esperimento.json"))):
        spec = json.load(open(path))
        spec["cartella"] = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "docs/audit"))
        specs.append(spec)
    pairs = L.cached_pairs(JUDGE)
    now = datetime.datetime.now().astimezone()
    queue = queue_state(now=now)
    me = open(os.path.abspath(__file__)).read()
    order = queue.get("_order") or []
    status = runner_status()
    modifiche = sorted((measure(s, pairs, queue, now) for s in specs), key=lambda e: e["data"], reverse=True)
    doc = {
        "versione_domande": L.VERSION,
        "giudice": JUDGE,
        "aggiornato": now.isoformat(timespec="minutes"),
        "minuti_per_blocco": round(queue.get("_minutes", 15.0)),
        "blocchi_in_coda": len(order),
        **estimate(queue, now, (status["ultimo_blocco"] or {}).get("updated") or None),
        **status,
        "storia_giri": storia_giri(modifiche),
        "modifiche": modifiche,
        "meta": [{"label": "experiment_rows.py", "value": me, "type": "code", "lang": "python"}],
    }
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(EXPERIMENTS, "modifiche.json")
    with open(out, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
