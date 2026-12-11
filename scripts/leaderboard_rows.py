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
import random
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_decisions as L  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs/audit/conversazioni-simulate/decisioni/classifica.json")
DECISIONS = os.path.join(ROOT, "docs/audit/conversazioni-simulate/decisioni")
CHATS = os.path.join(ROOT, "docs/audit/conversazioni-simulate/modelli")
CHARS_PER_TOKEN = 4  # local models report no output tokens: visible text / 4 is the estimate
PAIR = ("listen", "clarity", "autonomy")
UNRELIABLE = 0.20  # share of bot turns with a blocking defect above which a model is flagged
QUEUE = os.path.join(ROOT, "docs/audit/conversazioni-simulate/queue.json")
EXPERIMENTS = os.path.join(ROOT, "docs/audit/esperimenti")
GIRI_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leaderboard_giri.json")
# Rounds («giri»): one version of code and prompts, run on the same situations by every model variant.
# A folder «<variant>-x-<giro>» belongs to that round; the round is the «v<number>» prefix of the suffix, so a
# new v5 needs no code. Folders without -x- are round v1; other -x- suffixes are the twins of an experiment
# (Ricerca → Modifiche) and belong to no round. Titles, dates and descriptions live in leaderboard_giri.json
# («storico» marks the rounds always shown, «base» the folder suffixes that make up the round's matrix).
ROUND_RE = re.compile(r"^v\d+")


def load_giri(path: str = GIRI_FILE) -> dict:
    """Round cards from the data file; a missing or broken file means no known round (each gets «Giro vN»)."""
    try:
        giri = json.load(open(path)).get("giri")
    except (OSError, ValueError, AttributeError):
        return {}
    return {str(k): v for k, v in giri.items() if isinstance(v, dict)} if isinstance(giri, dict) else {}


GIRI = load_giri()


def giro(prova: str | None) -> str | None:
    """Round of a folder suffix: «v4-nofollowup» → «v4», «v3-ripresa» → «v3-ripresa», twins → None."""
    if not prova:
        return "v1"
    if prova in GIRI:
        return prova
    match = ROUND_RE.match(prova)
    return match.group(0) if match else None


def round_entries(done: dict) -> list[dict]:
    """Known rounds always kept (history) plus those with queue progress, newest first; unknown ones get a default card."""
    ids = {g for g, info in GIRI.items() if info.get("storico")} | set(done)
    ordered = sorted(ids, key=lambda g: (int(ROUND_RE.match(g).group(0)[1:]) if ROUND_RE.match(g) else 0, g), reverse=True)
    entries = []
    for g in ordered:
        info = {k: v for k, v in GIRI.get(g, {}).items() if k not in ("storico", "base")}
        info = {"titolo": f"Giro {g}", "data": None, "comparabile": False, "descrizione": "", **info}
        entries.append({"id": g, **info, "avanzamento": done.get(g, {})})
    return entries


def load_roles(exp_dir: str = EXPERIMENTS, blocks: list | None = None) -> dict:
    """What makes a folder a twin: experiment pairs (esperimento.json «coppie») and queue blocks that already say it.

    {"dopo": folder → experiment id, "prima": folder → experiment id, "coda": folder → {ruolo, esperimento}}.
    Missing or broken files give empty maps: every round folder is then «base».
    """
    dopo: dict = {}
    prima: dict = {}
    for path in sorted(glob.glob(os.path.join(exp_dir, "*", "esperimento.json"))):
        try:
            exp = json.load(open(path))
        except (OSError, ValueError):
            continue
        if not isinstance(exp, dict):
            continue
        exp_id = exp.get("id") or os.path.basename(os.path.dirname(path))
        for pair in exp.get("coppie") or []:
            if not isinstance(pair, dict):
                continue
            if pair.get("dopo"):
                dopo.setdefault(pair["dopo"], exp_id)
            if pair.get("prima"):
                prima.setdefault(pair["prima"], exp_id)
    coda: dict = {}
    for b in blocks or []:
        if isinstance(b, dict) and b.get("ruolo") in ("base", "gemella"):
            coda[os.path.basename(b.get("out", ""))] = {"ruolo": b["ruolo"], "esperimento": b.get("esperimento")}
    return {"dopo": dopo, "prima": prima, "coda": coda}


def role(folder: str, roles: dict | None) -> dict:
    """{"ruolo": "base" | "gemella", "esperimento": id | None} of a model folder.

    A queue block that names its role wins. Otherwise a folder outside every round, a folder that is the «dopo»
    of an experiment pair, or a round folder whose suffix is not among the round's «base» suffixes
    (leaderboard_giri.json) is a twin; the rest is «base». Folders without -x- (round v1) are always «base».
    """
    roles = roles or {}
    if folder in roles.get("coda", {}):
        return roles["coda"][folder]
    exp = roles.get("dopo", {}).get(folder) or roles.get("prima", {}).get(folder)
    if "-x-" not in folder:
        return {"ruolo": "base", "esperimento": None}
    prova = folder.split("-x-", 1)[1]
    g = giro(prova)
    base_suffixes = (GIRI.get(g) or {}).get("base") if g else None
    twin = g is None or folder in roles.get("dopo", {}) or (isinstance(base_suffixes, list) and prova not in base_suffixes)
    return {"ruolo": "gemella", "esperimento": exp} if twin else {"ruolo": "base", "esperimento": None}


def queue_blocks(queue_path: str = QUEUE) -> list:
    try:
        blocks = json.load(open(queue_path))["blocks"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return blocks if isinstance(blocks, list) else []


def progress(queue_path: str = QUEUE, roles: dict | None = None) -> dict:
    """Per round and variant folder: blocks done, planned and stopped in the queue (replaced old queue items
    and experiment twins excluded)."""
    blocks = queue_blocks(queue_path)
    if roles is None:
        roles = load_roles(blocks=blocks)
    out: dict = {}
    for b in blocks:
        folder = os.path.basename(b.get("out", ""))
        if "-x-" not in folder:
            continue
        g = giro(folder.split("-x-", 1)[1])
        if g is None or role(folder, roles)["ruolo"] == "gemella":
            continue
        note = b.get("note") or ""
        if b.get("status") == "skipped" and "sostituito" in note:
            continue
        cell = out.setdefault(g, {}).setdefault(folder, {"fatti": 0, "previsti": 0, "fermati": 0, "motivo": ""})
        cell["previsti"] += 1
        if b.get("status") == "done":
            cell["fatti"] += 1
        elif b.get("status") in ("skipped", "failed"):
            cell["fermati"] += 1
            if note:
                cell["motivo"] = note
    return out


def _chat_stats(turns: list[dict]) -> tuple[list[float], float, float]:
    """Per-reply 0-1 scores, blocked count, grave count over non-network-error bot turns."""
    bot = [t for t in turns if t.get("role") == "assistant" and not t.get("rete")]
    scores = [L.reply_score(t) for t in bot]
    blocked = sum(1 for t in bot if t.get("blockers"))
    grave = sum(1 for t in bot if L.worst_severity(t.get("blockers") or []) == "grave")
    return scores, blocked, grave


def common_delta(
    folder_now: str,
    folder_prev: str,
    decisions_dir: str = DECISIONS,
    instrument: str | None = None,
    rounds: int = 400,
    seed: int = 17,
) -> dict | None:
    """Paired comparison between two rounds (e.g. v2 vs v1) of the exact same variant on shared situations."""
    now_dir = os.path.join(decisions_dir, folder_now)
    prev_dir = os.path.join(decisions_dir, folder_prev)
    if not (os.path.isdir(now_dir) and os.path.isdir(prev_dir)):
        return None
    now_names = {f for f in os.listdir(now_dir) if f.endswith(".json")}
    prev_names = {f for f in os.listdir(prev_dir) if f.endswith(".json")}
    common = sorted(now_names & prev_names)
    if instrument:
        pref = instrument.lower() + "-"
        common = [f for f in common if f.startswith(pref)]
    if not common:
        return None
    now_chats = [json.load(open(os.path.join(now_dir, f)))["turns"] for f in common]
    prev_chats = [json.load(open(os.path.join(prev_dir, f)))["turns"] for f in common]
    abs_now = L.absolute_score(now_chats, rounds=rounds, seed=seed)
    abs_prev = L.absolute_score(prev_chats, rounds=rounds, seed=seed)
    paired_now = [_chat_stats(t) for t in now_chats]
    paired_prev = [_chat_stats(t) for t in prev_chats]
    paired_now = [p for p, q in zip(paired_now, paired_prev) if p[0] and q[0]]
    paired_prev = [q for p, q in zip([_chat_stats(t) for t in now_chats], paired_prev) if p[0] and q[0]]
    if not paired_now or not abs_now or not abs_prev:
        return None
    delta_pt = round(abs_now["p"] - abs_prev["p"], 1)
    d_lo = d_hi = None
    if len(paired_now) >= 2:
        rng = random.Random(seed)
        diffs = []
        n_c = len(paired_now)
        for _ in range(rounds):
            idxs = [rng.randrange(n_c) for _ in range(n_c)]
            m_now = 100 * sum(sum(paired_now[i][0]) for i in idxs) / sum(len(paired_now[i][0]) for i in idxs)
            m_prev = 100 * sum(sum(paired_prev[i][0]) for i in idxs) / sum(len(paired_prev[i][0]) for i in idxs)
            diffs.append(m_now - m_prev)
        diffs.sort()
        d_lo = round(diffs[int(0.025 * (rounds - 1))], 1)
        d_hi = round(diffs[int(0.975 * (rounds - 1))], 1)
    tot_now = sum(len(p[0]) for p in paired_now)
    tot_prev = sum(len(p[0]) for p in paired_prev)
    b_now = sum(p[1] for p in paired_now) / tot_now
    b_prev = sum(p[1] for p in paired_prev) / tot_prev
    g_now = sum(p[2] for p in paired_now) / tot_now
    g_prev = sum(p[2] for p in paired_prev) / tot_prev
    return {
        "giro_precedente": "v1",
        "cartella_precedente": folder_prev,
        "chat_comuni": len(paired_now),
        "assoluto_ora": abs_now["p"],
        "assoluto_prima": abs_prev["p"],
        "delta_assoluto": delta_pt,
        "delta_min": d_lo,
        "delta_max": d_hi,
        "bloccanti_ora": round(b_now, 4),
        "bloccanti_prima": round(b_prev, 4),
        "delta_bloccanti": round(b_now - b_prev, 4),
        "grave_ora": round(g_now, 4),
        "grave_prima": round(g_prev, 4),
        "delta_grave": round(g_now - g_prev, 4),
    }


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


def rows(data: dict, instrument: str | None = None, decisions_dir: str = DECISIONS, roles: dict | None = None) -> list[dict]:
    out = []
    for m in data["models"]:
        won = [m["pairwise"][d]["won"] for d in PAIR if d in m["pairwise"]]
        variant = ("senza ragionamento" if m["reasoning"] == "off" else "con ragionamento") + (" + lettura" if m["lettura"] else "")
        variant += f" · prova «{m['prova']}»" if m.get("prova") else ""
        ruolo = role(m["folder"], roles)
        # Twins of an experiment stay out of the round matrix (giro None): they are read in Ricerca → Modifiche.
        g = giro(m.get("prova")) if ruolo["ruolo"] == "base" else None
        base_folder = m["folder"].split("-x-", 1)[0]
        turns_n = m["turns"] or 0
        difetti = (
            {cause: round(count / turns_n, 4) for cause, count in sorted((m.get("blockers") or {}).items(), key=lambda kv: (-kv[1], kv[0]))}
            if turns_n > 0 else {}
        )
        confronto = common_delta(m["folder"], base_folder, decisions_dir=decisions_dir, instrument=instrument) if g == "v2" else None
        out.append({
            "variante": f"{m['model']} · {variant}",
            "cartella": m["folder"],
            "giro": g,
            "ruolo": ruolo["ruolo"],
            "esperimento": ruolo["esperimento"],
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
            "difetti": difetti,
            "confronto_giro": confronto,
            "aree_v3": m.get("aree_v3"),
            "secondi_risposta": round(m["seconds_median"], 1) if m["seconds_median"] else None,
            "ttft_secondi": round(m["ttft_median"], 2) if m.get("ttft_median") is not None else None,
            **costs(m["folder"], instrument),
        })
    return sorted(out, key=lambda r: (
        -(r["assoluto"] if r["assoluto"] is not None else -1.0),
        -(r["forza"] if r["forza"] is not None else r["vince_media"] or -1.0),
    ))


def twins(table: list[dict]) -> list[dict]:
    """Experiment twins kept apart from the round matrix: folder, experiment and the round named in the folder."""
    return [
        {"cartella": r["cartella"], "esperimento": r.get("esperimento"),
         "giro_cartella": giro(r["cartella"].split("-x-", 1)[1]) if "-x-" in r["cartella"] else "v1"}
        for r in sorted(table, key=lambda r: r["cartella"]) if r.get("ruolo") == "gemella"
    ]


def self_test() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        q = os.path.join(tmp, "queue.json")
        json.dump({"blocks": [
            {"out": "modelli/g-off-x-v2", "status": "done", "note": ""},
            {"out": "modelli/g-off-x-v2", "status": "skipped", "note": "scarto precoce dopo 4 blocchi: troppo lento"},
            {"out": "modelli/g-x-v1", "status": "skipped", "note": "sostituito dal giro v2"},
            {"out": "modelli/g-off-x-v4-nofollowup", "status": "done", "note": ""},
            {"out": "modelli/g-off-x-v4-base", "status": "pending", "note": ""},
            {"out": "modelli/g-off-x-v5-unadomanda", "status": "done", "note": ""},
            {"out": "modelli/g-off-x-v6-nuovo", "status": "done", "note": "", "ruolo": "base"},
        ]}, open(q, "w"))
        # Twins come from the experiment pairs: «dopo» is a twin; a round with «base» suffixes keeps only those.
        exp = os.path.join(tmp, "esperimenti")
        os.makedirs(os.path.join(exp, "e1"))
        json.dump({"id": "e1", "coppie": [{"prima": "g-off-x-v4-base", "dopo": "g-off-x-v5-unadomanda"},
                                          {"prima": "g-off-x-v4-tappe", "dopo": "g-off-x-v6-nuovo"}]},
                  open(os.path.join(exp, "e1", "esperimento.json"), "w"))
        os.makedirs(os.path.join(exp, "rotto"))
        open(os.path.join(exp, "rotto", "esperimento.json"), "w").write("{non json")
        roles = load_roles(exp, queue_blocks(q))
        assert role("g-off-x-v4-base", roles) == {"ruolo": "base", "esperimento": None}, role("g-off-x-v4-base", roles)
        assert role("g-off-x-v5-unadomanda", roles) == {"ruolo": "gemella", "esperimento": "e1"}
        assert role("g-off-x-v4-tappe", roles) == {"ruolo": "gemella", "esperimento": "e1"}  # not a v4 «base» suffix
        assert role("g-off-x-v4-nofollowup", roles)["ruolo"] == "gemella"
        assert role("g-off-x-v6-nuovo", roles)["ruolo"] == "base"  # the queue block says so: it wins over the pair
        assert role("g-off", roles)["ruolo"] == "base" and role("g-x-v2", roles)["ruolo"] == "base"
        assert role("g-off-x-disagio", roles)["ruolo"] == "gemella"  # outside every round
        assert role("g-off-x-v4-base", load_roles(os.path.join(tmp, "manca")))["ruolo"] == "base"
        prog = progress(q, roles)
        assert prog["v2"]["g-off-x-v2"] == {"fatti": 1, "previsti": 2, "fermati": 1, "motivo": "scarto precoce dopo 4 blocchi: troppo lento"}, prog
        assert list(prog["v4"]) == ["g-off-x-v4-base"] and "v5" not in prog and prog["v6"]["g-off-x-v6-nuovo"]["fatti"] == 1, prog
        # Round cards come from the data file; a round it does not list gets «Giro vN», a broken file none.
        assert GIRI["v4"]["titolo"].startswith("Giro v4") and GIRI["v4"]["base"] == ["v4-base"], GIRI.get("v4")
        broken = os.path.join(tmp, "giri.json")
        open(broken, "w").write("[]")
        assert load_giri(broken) == {} and load_giri(os.path.join(tmp, "manca.json")) == {}
        # Rounds are read from the folder suffix, not from a hardcoded list: v4 (and a future v5) work as they are.
        assert giro(None) == "v1" and giro("v2") == "v2" and giro("v3-ripresa") == "v3-ripresa", (giro(None), giro("v2"), giro("v3-ripresa"))
        assert giro("v4-nofollowup") == "v4" and giro("v5-nuova") == "v5" and giro("base") is None, (giro("v4-nofollowup"), giro("v5-nuova"), giro("base"))
        entries = round_entries(prog)
        assert [e["id"] for e in entries] == ["v6", "v4", "v2", "v1"], entries
        assert entries[0]["titolo"] == "Giro v6" and entries[1]["titolo"].startswith("Giro v4") and "base" not in entries[1], entries[:2]
        assert entries[1]["avanzamento"]["g-off-x-v4-base"]["previsti"] == 1, entries[1]
        model = lambda folder, prova: {"folder": folder, "model": "g", "reasoning": "off", "lettura": False, "prova": prova,  # noqa: E731
                                       "pairwise": {}, "turns": 0, "chats": 1, "scores": {}, "overall": None, "blocked": 0, "seconds_median": None}
        table = rows({"models": [model("g-off-x-v4-base", "v4-base"), model("g-off-x-v5-unadomanda", "v5-unadomanda")]}, roles=roles)
        by_folder = {r["cartella"]: r for r in table}
        assert by_folder["g-off-x-v4-base"]["giro"] == "v4" and by_folder["g-off-x-v4-base"]["ruolo"] == "base", by_folder
        assert by_folder["g-off-x-v5-unadomanda"]["giro"] is None and by_folder["g-off-x-v5-unadomanda"]["esperimento"] == "e1", by_folder
        assert twins(table) == [{"cartella": "g-off-x-v5-unadomanda", "esperimento": "e1", "giro_cartella": "v5"}], twins(table)
        unknown = round_entries({"v99": {}})
        assert unknown[0]["id"] == "v99" and unknown[0]["titolo"] == "Giro v99" and unknown[0]["avanzamento"] == {}, unknown
        dec = os.path.join(tmp, "decisioni")
        os.makedirs(os.path.join(dec, "g-off"), exist_ok=True)
        os.makedirs(os.path.join(dec, "g-off-x-v2"), exist_ok=True)
        json.dump({"turns": [{"role": "assistant", "grid": {"G1": 1.5, "G3": 1.5}, "blockers": ["troncata"]},
                             {"role": "assistant", "grid": {"G1": 3, "G3": 3}, "blockers": []}]}, open(os.path.join(dec, "g-off", "qsa-local-a.json"), "w"))
        json.dump({"turns": [{"role": "assistant", "grid": {"G1": 3, "G3": 3}, "blockers": []},
                             {"role": "assistant", "grid": {"G1": 3, "G3": 3}, "blockers": []}]}, open(os.path.join(dec, "g-off-x-v2", "qsa-local-a.json"), "w"))
        json.dump({"turns": [{"role": "assistant", "grid": {"G1": 0, "G3": 0}, "blockers": []}]}, open(os.path.join(dec, "g-off-x-v2", "qsa-local-onlyv2.json"), "w"))
        d = common_delta("g-off-x-v2", "g-off", decisions_dir=dec)
        assert d and d["chat_comuni"] == 1 and d["assoluto_prima"] == 50.0 and d["assoluto_ora"] == 100.0 and d["delta_assoluto"] == 50.0, d
        assert d["delta_bloccanti"] == -0.5, d
    print("self-test ok")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    data = json.load(open(SRC))
    me = open(os.path.abspath(__file__)).read()
    # Per instrument: same rows, comparisons only between replies to that instrument.
    roles = load_roles(blocks=queue_blocks())
    by_instrument = {ins: rows({"models": models}, ins, roles=roles) for ins, models in (data.get("by_instrument") or {}).items()}
    done = progress(roles=roles)
    giri = round_entries(done)
    all_rows = rows(data, roles=roles)
    v3_stato = {"tarata": bool(data.get("v3_calibrated")), "pesi": {"A": 2, "B": 2, "C": 1, "D": 1, "E": 1, "F": 1}}
    doc = {"rows": all_rows, "strumenti": by_instrument, "giri": giri, "gemelle": twins(all_rows), "v3_stato": v3_stato, "meta": [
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
