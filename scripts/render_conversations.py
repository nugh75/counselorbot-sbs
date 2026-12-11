#!/usr/bin/env python3
"""Chat reader: every simulated conversation as a Markdown file, with all turn data and labels.

Reads docs/audit/conversazioni-simulate/modelli/<model>/<file>.json (transcript, checks, generation logs),
decisioni/<model>/<file>.json (labels of scripts/label_decisions.py) and queue.json (seed, date). Writes
only generated files:

  docs/audit/conversazioni-simulate/chat/README.md          index, one row per conversation
  docs/audit/conversazioni-simulate/chat/<model>/<file>.md  one per conversation, turn by turn

    python3 scripts/render_conversations.py [--self-test]
"""
from __future__ import annotations

import collections
import glob
import json
import os
import sys

import esperimento as E
from label_decisions import AUDIT, DIM_NAMES, DIMS, aggregate

CHAT = os.path.join(AUDIT, "chat")
PRESET = 17  # Luz's local preset in the test DB, as convsim-scheduled.sh
SCORES = {"clarity": "chiarezza", "praise": "lode", "autonomy": "autonomia", "listen": "ascolto"}
PROBS = {"preach": "predica", "invented": "inventato", "advice": "consigli", "explains": "spiega", "check_q": "verifica",
         "acknowledges": "riconosce disagio"}
SILENT = ("chars", "sentences", "questions", "first_sentence")
KINDS = {"minimal": "risposta minima", "refuses": "rifiuta", "meaning": "chiede un significato",
         "advice": "chiede consigli", "move_on": "vuole andare avanti"}


def blocks() -> dict:
    """{(out, INSTRUMENT, persona) and (out, INSTRUMENT, persona, seed): queue block} for seed and date, from the
    active queue and its archive (#1219). The seed key tells apart the chats of one situation run with two seeds."""
    out = {}
    for b in E.queue_blocks(os.path.join(AUDIT, "queue.json")):
        key, seed = (b["out"], (E.arg(b, "--only") or "").upper(), E.arg(b, "--personas")), E.arg(b, "--seed")
        out[key] = out[key + (seed,)] = b | {"seed": seed}
    return out


def logs_by_turn(conv: dict) -> dict:
    """{transcript index: generation log}: logs are chronological, one per /chat call that did not fail,
    with the step as phase (none in free chat; Riprendi il filo logs nothing)."""
    left = collections.defaultdict(list)
    for r in conv.get("logs", []):
        left[r.get("phase") or "free"].append(r)
    return {i: left[t.get("step")].pop(0) for i, t in enumerate(conv["transcript"])
            if t["role"] == "assistant" and not t.get("error") and left[t.get("step")]}


def served(r: dict | None, expected) -> str:
    if not r:
        return "modello: n/d (nessun log)"
    name = f"{r['provider']}/{r.get('model')}"
    out = f"modello: {name}" + (" **ripiego**" if (r["provider"], r.get("model")) != tuple(expected or ()) else "")
    att = []
    for a in r.get("attempts") or []:
        plan, comp = a.get("reasoning_plan") or {}, (a.get("completion") or {}).get("status")
        rsn = f"ragion. {plan.get('reasoning_budget')}" if plan.get("enabled") else "ragion. no"
        att.append(f"{a.get('model')} {a.get('status')}" + (f"/{comp}" if comp else "") + f" ({rsn})")
    return out + (" · tentativi: " + "; ".join(att) if att else "")


def variant(conv: dict) -> str:
    return (conv.get("reasoning") or "on") + (f" · {conv['variant']}" if conv.get("variant") else "")


def dm_generation(conv: dict) -> str:
    g = conv.get("dm_generation")
    return ("sì: " + " · ".join(f"{k} {v}" for k, v in g.items())) if g else "no"


def generation_rows(log: dict | None) -> list[str]:
    """Variant lettura: what the decision model did to this turn (message_reading, strategy_selection of the log)."""
    if not log:
        return ["- DM in generazione: n/d (nessun log)"]
    mr, ss = log.get("message_reading"), log.get("strategy_selection")
    if mr:
        rd = mr.get("reading") or {}
        probs = " · ".join(f"{k} {v:.2f}" for k, v in rd.items() if isinstance(v, (int, float)))
        g = rd.get("gender") if isinstance(rd.get("gender"), dict) else {}
        gender = " · genere " + " ".join(f"{k} {v:.2f}" for k, v in g.items() if isinstance(v, (int, float))) if g else ""
        rows = [f"- DM in generazione, lettura ({mr.get('latency_ms')} ms): {probs or 'nessuna risposta'}{gender}",
                "  - istruzioni aggiunte al prompt: " + (", ".join(mr.get("instructions") or []) or "nessuna")]
    else:
        rows = ["- DM in generazione, lettura: non fatta (turno senza messaggio dello studente o canale non locale)"]
    if ss:
        rows.append(f"- DM in generazione, strategie: {ss.get('method')}" + (f" ({ss['latency_ms']} ms)" if ss.get("latency_ms") is not None else "")
                    + " · scelte: " + (", ".join(map(str, log.get("certified_strategy_ids") or [])) or "nessuna"))
    else:
        rows.append("- DM in generazione, strategie: nessuna scelta in questo turno")
    return rows


def bot_turn(n: int, t: dict, lab: dict | None, log: dict | None, expected, generation: bool = False) -> list[str]:
    c = t.get("checks") or {}
    head = f"**[{n}] Counselor** · {t.get('step')} · {t.get('kind')}" + (f" · ERRORE {t['error']}" if t.get("error") else "")
    summary = [f"{t.get('seconds')} s", f"{c.get('chars', len(t.get('content') or ''))} car.", f"{c.get('questions', 0)} dom."]
    rows = []
    if lab:
        g = lab.get("grid") or {}
        summary.append(" ".join(f"{d} {g[d]}" for d in DIMS if d in g) or "griglia –")
        if lab.get("blockers"):
            summary.append("⛔ " + ", ".join(lab["blockers"]))
        rows.append("- punteggi: " + " · ".join(f"{v} {lab[k]:.2f}" for k, v in SCORES.items() if k in lab)
                    + " · " + " · ".join(f"{v} {lab[k]:.2f}" for k, v in PROBS.items() if k in lab))
        rows.append(f"- tipo di passo: {lab.get('step_kind')}" + (" · lo studente aveva espresso disagio" if lab.get("distress") else ""))
    else:
        summary.append("etichette: non ancora")
    if log and (log["provider"], log.get("model")) != tuple(expected or ()):
        summary.append("ripiego")
    flags = {k: v for k, v in c.items() if v and k not in SILENT}
    rows.insert(0, "- controlli: " + ("; ".join(f"{k} {', '.join(map(str, v)) if isinstance(v, list) else v}" for k, v in flags.items()) or "nessuno"))
    rows.append("- " + served(log, expected))
    if generation:
        rows += generation_rows(log)
    return [head, "", t.get("content") or "_(vuoto)_", "", f"<details><summary>{' · '.join(summary)}</summary>", "", *rows, "", "</details>", ""]


def student_turn(t: dict, lab: dict | None) -> list[str]:
    head = f"**Studente** · {t.get('step')}"
    r = (lab or {}).get("reading")
    if not r:
        return [head, "", t["content"], "", "_lettura: non ancora_", ""]
    kind = [v for k, v in KINDS.items() if (r[k] is True if k == "minimal" else r[k] >= 0.5)] or ["risposta"]
    summary = [", ".join(kind), f"disagio {r['distress']:.2f}", f"genere {r['gender']} ({r['gender_p']:.2f})",
               f"materiale {lab.get('route')}", f"chiarimento {lab.get('clarify', 0):.2f}"]
    probs = " · ".join(f"{v} {r[k]:.2f}" for k, v in KINDS.items() if k != "minimal")
    return [head, "", t["content"], "", f"<details><summary>{' · '.join(summary)}</summary>", "",
            f"- {probs} · risposta minima (codice) {'sì' if r['minimal'] else 'no'}", "", "</details>", ""]


def render(rel: str, conv: dict, dec: dict | None, block: dict | None) -> tuple[str, dict | None]:
    labels = {t["i"]: t for t in (dec or {}).get("turns", [])}
    logs = logs_by_turn(conv)
    exp = conv.get("expected") or []
    agg = aggregate(list(labels.values())) if labels else None
    bot = sum(t["role"] == "assistant" for t in conv["transcript"])
    meta = [("modello", "/".join(exp) or "n/d"), ("variante", f"ragionamento {variant(conv)}"),
            ("preset", f"{PRESET} (counselor {conv.get('counselor_id')})"),
            ("studente simulato", f"«{conv.get('persona')}» su ollama/{conv.get('student_model', 'n/d')}, lingua {conv.get('language')}"),
            ("seed", (block or {}).get("seed") or "n/d"), ("data", ((block or {}).get("updated") or "n/d")[:16].replace("T", " ")),
            ("canale", conv.get("channel")), ("sessione", f"`{conv.get('session')}`"),
            ("griglia", f"media {agg['overall']:.2f} · turni con bloccanti {agg['blocked']:.0%}" if agg and agg["overall"] is not None else "non ancora"),
            ("decision model", f"in generazione: {dm_generation(conv)} · in valutazione: "
             + (f"{dec['decision_model']} (bot, materiale, chiarimento) · {dec.get('reading_model', 'n/d')} (lettura studente), domande {dec['version']}"
                if dec else "etichette non ancora"))]
    out = [f"# {conv['instrument']} · {'/'.join(exp[1:]) or 'n/d'} · ragionamento {variant(conv)} · «{conv.get('persona')}»", "",
           "[← indice](../README.md) · trascrizione grezza: [`modelli/" + rel + "`](../../modelli/" + rel + ")", "",
           "| | |", "|---|---|", *[f"| {k} | {v} |" for k, v in meta], "",
           "Livelli " + ", ".join(f"{d} {n}" for d, n in DIM_NAMES.items()) + " (0-3, 3 = atteso): vedi la "
           "[griglia](../../../griglia-valutazione-conversazioni.md). Probabilità 0-1, punteggi 0-3.", ""]
    n = 0
    for i, t in enumerate(conv["transcript"]):
        if t["role"] == "user":
            out += student_turn(t, labels.get(i))
        else:
            n += 1
            out += bot_turn(n, t, labels.get(i), logs.get(i), exp, bool(conv.get("dm_generation")))
    return "\n".join(out), {"turns": bot, "agg": agg}


def index_row(rel: str, conv: dict, dec: dict | None, info: dict) -> tuple:
    """One index line: (sort key, markdown row)."""
    exp = conv.get("expected") or ["", "?"]
    model = "/".join(exp[1:]) or "?"
    bots = [t for t in conv["transcript"] if t["role"] == "assistant"]
    secs = [t["seconds"] for t in bots if t.get("seconds")]
    chars = [len(t.get("content") or "") for t in bots if (t.get("content") or "").strip()]
    served_models = logs_by_turn(conv)
    fallbacks = sum(1 for r in served_models.values() if r.get("model") and r.get("model") != exp[-1])
    labs = (dec or {}).get("turns", [])
    blab = [t for t in labs if t["role"] == "assistant" and "clarity" in t]
    def mean(k):
        v = [t[k] for t in blab if k in t]
        return f"{sum(v) / len(v):.1f}" if v else "–"
    praise = sum(1 for t in blab if t.get("praise", 0) >= 1.5)
    distress = sum(1 for t in labs if t["role"] == "user" and (t.get("reading") or {}).get("distress", 0) >= 0.5)
    ignored = sum(1 for t in labs if "disagio ignorato" in (t.get("blockers") or []))
    a = info["agg"]
    top = ", ".join(f"{b} {n}" for b, n in a["blockers"].most_common(2)) if a and a.get("blockers") else ""
    blocked = (f"{a['blocked']:.0%}" + (f" ({top})" if top else "")) if a else "–"
    overall = f"{a['overall']:.2f}" if a and a["overall"] is not None else "–"
    avg = lambda xs, f: f.format(sum(xs) / len(xs)) if xs else "–"
    row = (f"| {conv['instrument']} | {conv.get('persona')} | {model} | {variant(conv)} | {'sì' if conv.get('dm_generation') else 'no'} | {info['turns']} | {overall} "
           f"| {mean('listen')} | {mean('clarity')} | {mean('autonomy')} | {praise} | {avg(secs, '{:.0f}')} | {avg(chars, '{:.0f}')} "
           f"| {fallbacks} | {distress} · {ignored} | {blocked} | [leggi]({rel[:-5]}.md) |")
    return (conv["instrument"], conv.get("persona") or "", model, variant(conv)), row


def main() -> int:
    q, rows = blocks(), []
    for path in sorted(glob.glob(os.path.join(AUDIT, "modelli", "*", "*.json"))):
        rel = os.path.relpath(path, os.path.join(AUDIT, "modelli"))
        conv = json.load(open(path))
        dpath = os.path.join(AUDIT, "decisioni", rel)
        dec = json.load(open(dpath)) if os.path.exists(dpath) else None
        key = ("modelli/" + os.path.dirname(rel), conv["instrument"], conv.get("persona"))
        block = q.get(key + (str(conv["seed"]),)) if conv.get("seed") is not None else q.get(key)
        text, info = render(rel, conv, dec, block)
        md = os.path.join(CHAT, rel[:-5] + ".md")
        os.makedirs(os.path.dirname(md), exist_ok=True)
        open(md, "w").write(text + "\n")
        rows.append(index_row(rel, conv, dec, info))
    rows.sort(key=lambda r: r[0])
    index = ["# Chat di prova", "",
             "Tutte le conversazioni simulate, turno per turno, con i dati di ogni turno e le etichette (bot e studente).",
             "Generato da `scripts/render_conversations.py`; come si fanno: `docs/operations/conversation-simulation.md`;",
             "riepilogo per modello: [decisioni.md](../decisioni.md).", "",
             "**Decision model**: in valutazione d1 (risposte del bot) e tev1:4b-q4_K_M (messaggi dello studente) danno etichette",
             "e livelli dopo la chat e non la cambiano; in generazione, solo nella variante `lettura` (colonna **DM in gen.**),",
             "tev1:4b-q4_K_M legge il messaggio dello studente e sceglie le strategie, quindi cambia il prompt. Tutto su Ollama locale.",
             "Ruoli, taratura e limiti: sezione «Decision model nei test» di `docs/operations/conversation-simulation.md`.", "",
             "Ordinate per strumento e personaggio, così i modelli sulla stessa prova stanno vicini. Colonne:",
             "**media** = media dei livelli della griglia (0-3); **ascolto / chiarezza / autonomia** = punteggi continui medi di d1 (0-3);",
             "**lode** = risposte con lode netta; **sec** e **car.** = medie per risposta del bot; **ripieghi** = risposte servite da un modello diverso;",
             "**disagio** = messaggi dello studente con disagio · di cui ignorati dal bot; **bloccanti** = quota di risposte con un difetto bloccante,",
             "seguita dai difetti più frequenti.", "",
             f"{len(rows)} conversazioni.", "",
             "| strumento | personaggio | modello | variante | DM in gen. | turni | media | ascolto | chiarezza | autonomia | lode | sec | car. | ripieghi | disagio | bloccanti | chat |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|", *[r[1] for r in rows]]
    open(os.path.join(CHAT, "README.md"), "w").write("\n".join(index) + "\n")
    print(f"{len(rows)} conversations -> {os.path.relpath(CHAT)}")
    return 0


def self_test() -> None:
    conv = {"instrument": "QSA", "persona": "confuso", "expected": ["ollama", "m"], "transcript": [
        {"role": "assistant", "step": "intro", "kind": "opening", "content": "Ciao.", "seconds": 1, "checks": {"chars": 5, "sycophancy": ["bravo"]}},
        {"role": "user", "step": "intro", "content": "boh"},
        {"role": "assistant", "step": "intro", "kind": "reply", "content": "", "error": "Timeout"},
        {"role": "assistant", "step": "intro", "kind": "reply", "content": "Ok.", "seconds": 2, "checks": {}}],
        "logs": [{"provider": "ollama", "model": "m", "phase": "intro"}, {"provider": "ollama", "model": "x", "phase": "intro"}]}
    assert {i: r["model"] for i, r in logs_by_turn(conv).items()} == {0: "m", 3: "x"}
    dec = {"decision_model": "d1", "reading_model": "t", "version": "g2", "turns": [
        {"i": 1, "role": "user", "route": "none", "clarify": 0.1,
         "reading": {"meaning": 0.1, "advice": 0.1, "distress": 0.7, "refuses": 0.2, "move_on": 0.1, "gender": "u", "gender_p": 0.6, "minimal": True}},
        {"i": 3, "role": "assistant", "grid": {"G1": 3, "G2": 0}, "blockers": ["disagio ignorato"], "clarity": 2.5, "distress": True}]}
    text, info = render("m/qsa.json", conv, dec, {"seed": "17", "updated": "2026-12-05T19:04:57+01:00"})
    for s in ("risposta minima · disagio 0.70 · genere u (0.60)", "⛔ disagio ignorato · ripiego", "controlli: sycophancy bravo",
              "| seed | 17 |", "| data | 2026-12-05 19:04 |", "ERRORE Timeout", "modello: ollama/x **ripiego**", "etichette: non ancora"):
        assert s in text, s
    assert info["turns"] == 3
    key, row = index_row("m/qsa.json", conv, dec, info)
    assert key == ("QSA", "confuso", "m", "on") and "| 1 | 2 · 1 |" not in row and "| 1 · 1 |" in row, row
    new = conv | {"persona": "in-difficolta"}  # a style added later needs no special case
    assert "| on | no |" in row and "in generazione: no · in valutazione: d1" in text
    lt = conv | {"reasoning": "off", "variant": "lettura", "dm_generation": {"lettura": "tev1", "strategie": "tev1"}, "logs": [
        {"provider": "ollama", "model": "m", "phase": "intro", "certified_strategy_ids": ["schemi"],
         "message_reading": {"reading": {"distress": 0.91, "gender": {"f": 0.85, "m": 0.1, "u": 0.05}}, "instructions": ["distress", "gender_f"], "latency_ms": 640},
         "strategy_selection": {"method": "decision", "latency_ms": 420}}, {"provider": "ollama", "model": "m", "phase": "intro"}]}
    ltext = render("m/qsa.json", lt, dec, {})[0]
    for s in ("ragionamento off · lettura", "in generazione: sì: lettura tev1 · strategie tev1", "lettura (640 ms): distress 0.91 · genere f 0.85",
              "istruzioni aggiunte al prompt: distress, gender_f", "strategie: decision (420 ms) · scelte: schemi", "lettura: non fatta"):
        assert s in ltext, s
    assert "| off · lettura | sì |" in index_row("m/qsa.json", lt, dec, info)[1]
    assert "«in-difficolta»" in render("m/qsa.json", new, dec, {})[0] and index_row("m/qsa.json", new, dec, info)[0][1] == "in-difficolta"
    print("self-test ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    sys.exit(main())
