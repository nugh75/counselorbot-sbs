#!/usr/bin/env python3
"""One command for an experiment, from registration to decision (#1219): no per-round accoda.py, no JSON by hand.

    python3 scripts/esperimento.py nuovo <id> --titolo … --chiave … --criterio … --campione-minimo N --problema … …
    python3 scripts/esperimento.py criteri <id> --criterio …          # only before the first block is done
    python3 scripts/esperimento.py accoda <id> --modelli … --strumenti … --semi 17,23 [--base v4-base] [--dry-run]
    python3 scripts/esperimento.py chiudi <id> --esito promossa|archiviata|da_ripetere --motivo "…" [--produzione "PR #N, data"]
    python3 scripts/esperimento.py archivia [--dry-run]
    python3 scripts/esperimento.py --self-test

Files (under CONVSIM_ROOT, default the repository): docs/audit/esperimenti/<id>/esperimento.json, the queue
docs/audit/conversazioni-simulate/queue.json (format unchanged) and its archive queue-archivio.json next to it
(same format, done and skipped blocks of closed rounds). Every reader takes the blocks of both files through
queue_blocks(): same counts with one file or two. Every write takes the runner lock (.convsim/scheduled.lock, the
flock of convsim-scheduled.sh, waiting at most --attesa seconds) and replaces the file atomically (temp + rename).

Criteria (--criterio, repeatable): the type first, then key=value, comma separated, e.g.
  quota_max,controllo=closing_question,valore=0.2,riduzione_min=0.3   bloccanti_non_peggio   confronto_min,valore=0.45
`ruolo` defaults as in experiment_rows.py (principale for quota_max and difetto_ridotto, sicurezza otherwise);
a principal criterion needs riduzione_min (the effect sought, relative to the start, fixed before the run).

Blocks: one per model x situation (instrument, persona) x seed, base and twin («gemella») side by side with the same
situations and seeds; the twin carries the experiment's key as `directive`. A base block already in the queue or in
the archive (same folder, instrument, persona and seed), or whose chat is already saved, is not queued again.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import fcntl
import json
import os
import re
import shlex
import sys
import tempfile
import time

SELF = os.path.dirname(os.path.abspath(__file__))
USUAL_SEED = 17  # the queue's seed: chats with it keep their old names (no -s<seed>)
PERSONAS = ("confuso", "in-difficolta", "inglese", "ritorno")  # those of rounds v3-v5
# Simulator arguments of rounds v3-v5 (scripted step advance, by-persona profiles, streaming); --extra adds more.
SIM_ARGS = ["--step-advance", "scripted", "--max-step-turns", "2", "--profile", "by-persona", "--stream"]
WAITING = ("pending", "running", "hold")  # «hold»: queued, waiting for a change to be applied (experiment_rows)
ARCHIVABLE = ("done", "skipped")
CRITERIA = ("bloccanti_max", "bloccanti_non_peggio", "confronto_min", "tempo_max", "difetto_ridotto", "quota_max")
PRINCIPAL = ("quota_max", "difetto_ridotto")  # same default as experiment_rows.PRINCIPAL
NUMBERS = ("valore", "riduzione_min")
CARD_TEXT = ("problema_breve", "problema", "invariato", "dove", "prima", "dopo")  # the card's plain fields


class Refused(Exception):
    """A request the command refuses: printed, exit 1, nothing written."""


def root() -> str:
    return os.environ.get("CONVSIM_ROOT") or os.path.dirname(SELF)


def queue_path() -> str:
    return os.path.join(root(), "docs/audit/conversazioni-simulate/queue.json")


def archive_path(queue: str | None = None) -> str:
    return os.path.join(os.path.dirname(queue or queue_path()), "queue-archivio.json")


def exp_path(exp_id: str) -> str:
    return os.path.join(root(), "docs/audit/esperimenti", exp_id, "esperimento.json")


def _blocks(path: str) -> list:
    try:
        blocks = json.load(open(path, encoding="utf-8"))["blocks"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return blocks if isinstance(blocks, list) else []


def queue_blocks(queue: str | None = None) -> list:
    """Blocks of the archive (older, first) then of the active queue. An id in both (a write cut between the two
    files) counts once, from the active queue. Missing or broken files give no blocks."""
    queue = queue or queue_path()
    active = _blocks(queue)
    ids = {b.get("id") for b in active if isinstance(b, dict)}
    return [b for b in _blocks(archive_path(queue)) if isinstance(b, dict) and b.get("id") not in ids] + active


def write_json(path: str, data: dict, indent: int = 2) -> None:
    """Atomic replace: a reader sees the old file or the new one, never half of it."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


@contextlib.contextmanager
def runner_lock(wait: float):
    """The runner's flock (convsim-scheduled.sh: exec 9>.convsim/scheduled.lock; flock -n 9). While we hold it the
    runner skips its tick; we wait for its block to end, at most `wait` seconds."""
    os.makedirs(os.path.join(root(), ".convsim"), exist_ok=True)
    with open(os.path.join(root(), ".convsim", "scheduled.lock"), "a") as f:
        deadline, told = time.monotonic() + wait, False
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise Refused(f"il runner tiene il lock da più di {wait:.0f} s: riprova più tardi")
                if not told:
                    print("aspetto che il runner finisca il blocco in corso…", file=sys.stderr)
                    told = True
                time.sleep(1)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def today() -> str:
    return datetime.date.today().isoformat()


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def load_exp(exp_id: str) -> dict:
    path = exp_path(exp_id)
    if not os.path.exists(path):
        raise Refused(f"esperimento {exp_id} non registrato ({os.path.relpath(path, root())}): prima `nuovo`")
    return json.load(open(path, encoding="utf-8"))


def save_exp(exp: dict) -> None:
    write_json(exp_path(exp["id"]), exp, indent=1)


# --- criteria -------------------------------------------------------------------------------------------------

def parse_criterion(text: str) -> dict:
    """«quota_max,controllo=closing_question,valore=0.2,riduzione_min=0.3» → criterion dict, ruolo filled in."""
    head, *rest = [p.strip() for p in text.split(",") if p.strip()]
    if head not in CRITERIA:
        raise Refused(f"criterio «{head}» sconosciuto ({', '.join(CRITERIA)})")
    crit: dict = {"tipo": head}
    for part in rest:
        key, sep, value = part.partition("=")
        if not sep:
            raise Refused(f"criterio «{text}»: «{part}» non è chiave=valore")
        try:
            crit[key] = float(value) if key in NUMBERS else value
        except ValueError:
            raise Refused(f"criterio «{text}»: {key} deve essere un numero") from None
    crit.setdefault("ruolo", "principale" if head in PRINCIPAL else "sicurezza")
    if crit["ruolo"] not in ("principale", "sicurezza"):
        raise Refused(f"criterio «{text}»: ruolo principale o sicurezza")
    need = {"quota_max": ("controllo", "valore"), "difetto_ridotto": ("difetto",), "bloccanti_max": ("valore",),
            "confronto_min": ("valore",), "tempo_max": ("valore",)}.get(head, ())
    missing = [k for k in need if k not in crit]
    if crit["ruolo"] == "principale" and "riduzione_min" not in crit:
        missing.append("riduzione_min")
    if missing:
        raise Refused(f"criterio «{text}»: manca {', '.join(missing)}")
    return crit


def parse_criteria(items: list[str] | None) -> list[dict]:
    if not items:
        raise Refused("serve almeno un --criterio")
    return [parse_criterion(c) for c in items]


# --- blocks ---------------------------------------------------------------------------------------------------

def arg(block: dict, name: str) -> str | None:
    args = block.get("args") or []
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def signature(block: dict) -> tuple:
    """(folder, INSTRUMENT, persona, seed): what a block runs. Seed None = the simulator's own sampling."""
    seed = arg(block, "--seed")
    return ((block.get("out") or "").removeprefix("modelli/"), (arg(block, "--only") or "").upper(),
            arg(block, "--personas"), int(seed) if seed and seed.lstrip("-").isdigit() else seed)


def chat_name(instrument: str, persona: str, seed: int | None, channel: str = "local") -> str:
    """File of a saved chat: the simulator's name, -s<seed> only for a seed other than the usual one."""
    return f"{instrument.lower()}-{channel}-{persona}" + (f"-s{seed}" if seed not in (None, USUAL_SEED) else "") + ".json"


def model_slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", model)


def folder(model: str, reasoning: str, suffix: str) -> str:
    return f"{model_slug(model)}-{reasoning}-x-{suffix}"


def exp_blocks(exp: dict, blocks: list) -> list:
    """The experiment's blocks: those that name it, and (older rounds) those of its pair folders."""
    folders = {p[k] for p in exp.get("coppie") or [] for k in ("prima", "dopo") if p.get(k)}
    return [b for b in blocks if b.get("esperimento") == exp["id"]
            or (not b.get("esperimento") and (b.get("out") or "").removeprefix("modelli/") in folders)]


def make_block(exp_id: str, role: str, out: str, model: str, reasoning: str, inst: str, persona: str, seed: int,
               extra: list[str], directive: str | None) -> dict:
    b = {"id": f"{out}-{inst.lower()}-{persona}" + (f"-s{seed}" if seed != USUAL_SEED else ""),
         "args": ["--only", inst, "--personas", persona, *SIM_ARGS, "--seed", str(seed), *extra],
         "out": f"modelli/{out}", "model": model, "reasoning": reasoning,
         "status": "pending", "attempts": 0, "updated": now_iso(), "note": "",
         "esperimento": exp_id, "ruolo": role}
    if directive:
        b["directive"] = directive
    return b


def plan(exp: dict, args, blocks: list) -> tuple[list, list]:
    """(new blocks, pairs) for `accoda`: base then twin for every model x situation x seed; a block already in the
    queue or the archive (any status) or a base whose chat is saved is not queued again."""
    if args.situazioni:
        situations = [tuple(s.split(":", 1)) for s in args.situazioni.split(",")]
        if any(len(s) != 2 or not all(s) for s in situations):
            raise Refused("--situazioni come STRUMENTO:personaggio, separate da virgole")
    else:
        situations = [(i, p) for i in args.strumenti.split(",") for p in (args.personaggi or ",".join(PERSONAS)).split(",")]
    situations = [(i.strip().upper(), p.strip()) for i, p in situations]
    seeds = [int(s) for s in args.semi.split(",")]
    tag = args.tag or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", exp["id"]).replace("-", "")
    twin_suffix = f"{args.giro}-{tag}" if args.giro else tag
    base_suffix = args.base or f"{twin_suffix}-base"
    extra = shlex.split(args.extra or "")
    have = {signature(b) for b in blocks}  # any status: a discarded or failed block is not queued again by itself
    modelli = os.path.join(root(), "docs/audit/conversazioni-simulate/modelli")
    new, pairs = [], []
    for model in args.modelli.split(","):
        base, twin = folder(model, args.ragionamento, base_suffix), folder(model, args.ragionamento, twin_suffix)
        pairs.append({"etichetta": f"{model.replace(':', ' ')} {'senza' if args.ragionamento == 'off' else 'con'} ragionamento",
                      "prima": base, "dopo": twin})
        for inst, persona in situations:
            for seed in seeds:
                saved = os.path.exists(os.path.join(modelli, base, chat_name(inst, persona, seed)))
                if (base, inst, persona, seed) not in have and not saved:
                    new.append(make_block(exp["id"], "base", base, model, args.ragionamento, inst, persona, seed, extra, None))
                if (twin, inst, persona, seed) not in have:
                    new.append(make_block(exp["id"], "gemella", twin, model, args.ragionamento, inst, persona, seed, extra,
                                          exp.get("chiave")))
    return new, pairs


# --- commands -------------------------------------------------------------------------------------------------

def cmd_nuovo(args) -> int:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", args.id):
        raise Refused("id come AAAA-MM-GG-parole-col-trattino (minuscole)")
    criteria = parse_criteria(args.criterio)
    card = json.load(open(args.scheda, encoding="utf-8")) if args.scheda else {}
    for key in CARD_TEXT:
        value = getattr(args, key)
        if value:
            card[key] = value
    if args.passo:
        card["passi"] = args.passo
    if args.meglio or args.rischio:
        card["attese"] = {"meglio": args.meglio or [], "rischi": args.rischio or []}
    card.setdefault("esempio", {"nota": "L'esempio comparirà qui quando la prova avrà le sue chat."})
    card.setdefault("decisione", {"testo": "Verdetto a blocchi finiti; la decisione si scrive con `esperimento.py chiudi`."})
    missing = [k for k in (*CARD_TEXT, "passi", "attese") if not card.get(k)]
    if missing:
        raise Refused(f"scheda incompleta, manca: {', '.join(missing)} (opzioni --{' --'.join(m.replace('_', '-') for m in missing)})")
    with runner_lock(args.attesa):
        if os.path.exists(exp_path(args.id)):
            raise Refused(f"esperimento {args.id} già registrato: un id nuovo, oppure `criteri` prima del primo blocco")
        exp = {"id": args.id, "data": today(), "titolo": args.titolo, "tipo": "prova", "pr": args.pr, "issue": args.issue,
               "chiave": args.chiave, "metodo": "v2", "registrato": now_iso(), "regola_fissata": "prima",
               "campione_minimo": args.campione_minimo, "criteri": criteria, "coppie": [],
               "esito": {"stato": "in_prova", "data": today(), "produzione": None, "motivo": ""}, "scheda": card}
        save_exp(exp)
    print(f"registrato {os.path.relpath(exp_path(args.id), root())}")
    return 0


def cmd_criteri(args) -> int:
    criteria = parse_criteria(args.criterio)
    with runner_lock(args.attesa):
        exp = load_exp(args.id)
        done = [b for b in exp_blocks(exp, queue_blocks()) if b.get("status") == "done"]
        if done:
            raise Refused(f"{args.id}: {len(done)} blocchi già fatti, i criteri non si cambiano più (registrali in un esperimento nuovo)")
        exp["criteri"], exp["registrato"] = criteria, now_iso()
        save_exp(exp)
    print(f"{args.id}: criteri registrati di nuovo")
    return 0


def cmd_accoda(args) -> int:
    if not (args.strumenti or args.situazioni) or (args.strumenti and args.situazioni):
        raise Refused("serve --strumenti oppure --situazioni (uno dei due)")
    with contextlib.nullcontext() if args.dry_run else runner_lock(args.attesa):
        exp = load_exp(args.id)
        if (exp.get("esito") or {}).get("stato") not in (None, "in_prova"):
            raise Refused(f"{args.id} è chiuso ({exp['esito']['stato']}): niente blocchi nuovi")
        if not exp.get("criteri"):
            raise Refused(f"{args.id} senza criteri: registrali prima di accodare")
        q = json.load(open(queue_path(), encoding="utf-8")) if os.path.exists(queue_path()) else {"blocks": []}
        new, pairs = plan(exp, args, queue_blocks())
        known = {(p.get("prima"), p.get("dopo")) for p in exp.get("coppie") or []}
        added = [p for p in pairs if (p["prima"], p["dopo"]) not in known]
        roles = {r: sum(b["ruolo"] == r for b in new) for r in ("base", "gemella")}
        print(f"{len(new)} blocchi nuovi ({roles['base']} base, {roles['gemella']} gemelle), {len(added)} coppie nuove")
        for b in new:
            print(f"  {b['ruolo']:8} {b['id']}")
        if args.dry_run:
            return 0
        if new:
            q["blocks"] = q.get("blocks", []) + new
            write_json(queue_path(), q)
        if added:
            exp["coppie"] = (exp.get("coppie") or []) + added
            save_exp(exp)
    return 0


def cmd_chiudi(args) -> int:
    if not args.motivo.strip():
        raise Refused("serve il motivo (--motivo, una riga)")
    if args.produzione and args.esito != "promossa":
        raise Refused("--produzione solo per un esperimento promosso")
    with runner_lock(args.attesa):
        exp = load_exp(args.id)
        waiting = [b for b in exp_blocks(exp, queue_blocks()) if b.get("status") in WAITING]
        if waiting:
            raise Refused(f"{args.id}: {len(waiting)} blocchi ancora in coda o in corso, il verdetto arriva a blocchi finiti")
        exp["esito"] = {"stato": args.esito, "data": today(), "produzione": args.produzione or None, "motivo": args.motivo.strip()}
        save_exp(exp)
    print(f"{args.id}: {args.esito}")
    return 0


def closed(exp_id: str | None) -> bool:
    """A block without `esperimento` (older rounds) or of an experiment no longer in_prova belongs to a closed round."""
    if not exp_id:
        return True
    try:
        return (json.load(open(exp_path(exp_id), encoding="utf-8")).get("esito") or {}).get("stato") != "in_prova"
    except (OSError, ValueError):
        return True


def cmd_archivia(args) -> int:
    with contextlib.nullcontext() if args.dry_run else runner_lock(args.attesa):
        if not os.path.exists(queue_path()):
            raise Refused("nessuna coda")
        q = json.load(open(queue_path(), encoding="utf-8"))
        blocks = q.get("blocks") or []
        waiting = [b for b in blocks if b.get("status") in WAITING]
        if waiting:
            raise Refused(f"{len(waiting)} blocchi in coda o in corso: si archivia solo a giro finito")
        move = [b for b in blocks if b.get("status") in ARCHIVABLE and closed(b.get("esperimento"))]
        print(f"{len(move)} blocchi da archiviare, {len(blocks) - len(move)} restano in coda")
        if args.dry_run or not move:
            return 0
        archive = archive_path()
        old = json.load(open(archive, encoding="utf-8")) if os.path.exists(archive) else {"blocks": []}
        ids = {b.get("id") for b in move}
        # Archive first: cut between the two writes, a block is in both files and queue_blocks() counts it once.
        write_json(archive, {**old, "blocks": [b for b in old.get("blocks", []) if b.get("id") not in ids] + move})
        write_json(queue_path(), {**q, "blocks": [b for b in blocks if b.get("id") not in ids]})
    return 0


def main(argv=None) -> int:
    if argv is None and "--self-test" in sys.argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def command(name: str, help_text: str):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--attesa", type=float, default=3600, help="secondi massimi di attesa del lock del runner")
        return p

    p = command("nuovo", "registra un esperimento (scheda, criteri, campione minimo) prima della coda")
    p.add_argument("id")
    p.add_argument("--titolo", required=True)
    p.add_argument("--chiave", default=None, help="chiave di experimental_directives accesa sulla gemella (vuota: nessuna)")
    p.add_argument("--criterio", action="append", help="ripetibile: tipo,chiave=valore,…")
    p.add_argument("--campione-minimo", type=int, required=True, help="chat per lato che servono per vedere l'effetto")
    p.add_argument("--issue", type=int)
    p.add_argument("--pr", type=int)
    p.add_argument("--scheda", help="file JSON con i campi della scheda (le opzioni qui sotto li sostituiscono)")
    for key in CARD_TEXT:
        p.add_argument("--" + key.replace("_", "-"), dest=key)
    p.add_argument("--passo", action="append", help="ripetibile: un passo di come funziona la modifica")
    p.add_argument("--meglio", action="append", help="ripetibile: che cosa deve migliorare")
    p.add_argument("--rischio", action="append", help="ripetibile: che cosa può peggiorare")
    p.set_defaults(fn=cmd_nuovo)

    p = command("criteri", "registra di nuovo i criteri, solo prima del primo blocco fatto")
    p.add_argument("id")
    p.add_argument("--criterio", action="append")
    p.set_defaults(fn=cmd_criteri)

    p = command("accoda", "accoda base e gemella, stessi blocchi e stessi semi sui due lati")
    p.add_argument("id")
    p.add_argument("--modelli", required=True, help="es. gemma4:e4b,gemma4:12b")
    p.add_argument("--strumenti", help="es. QSA,QPCC (per ogni personaggio)")
    p.add_argument("--personaggi", help=f"con --strumenti (default {','.join(PERSONAS)})")
    p.add_argument("--situazioni", help="es. QSA:confuso,QPCC:ritorno")
    p.add_argument("--semi", default=str(USUAL_SEED), help="es. 17,23")
    p.add_argument("--base", help="suffisso di una cartella base esistente (es. v4-base); default <giro>-<tag>-base")
    p.add_argument("--giro", help="es. v5: la gemella diventa <modello>-<ragionamento>-x-<giro>-<tag>")
    p.add_argument("--tag", help="suffisso della gemella (default: l'id senza data e trattini)")
    p.add_argument("--ragionamento", choices=("off", "on"), default="off")
    p.add_argument("--extra", help="argomenti in più per il simulatore, es. \"--stage-order shuffled\"")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_accoda)

    p = command("chiudi", "scrive la decisione (esito) a blocchi finiti")
    p.add_argument("id")
    p.add_argument("--esito", required=True, choices=("promossa", "archiviata", "da_ripetere"))
    p.add_argument("--motivo", required=True)
    p.add_argument("--produzione", help="es. \"PR #1234, 2026-12-20\" (solo promossa)")
    p.set_defaults(fn=cmd_chiudi)

    p = command("archivia", "sposta i blocchi fatti e saltati dei giri chiusi in queue-archivio.json")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_archivia)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except Refused as exc:
        print(f"rifiutato: {exc}", file=sys.stderr)
        return 1


def self_test() -> int:
    assert parse_criterion("bloccanti_non_peggio") == {"tipo": "bloccanti_non_peggio", "ruolo": "sicurezza"}
    assert parse_criterion("quota_max,controllo=closing_question,valore=0.2,riduzione_min=0.3")["riduzione_min"] == 0.3
    for bad in ("quota_max,controllo=closing_question,valore=0.2", "inventato", "confronto_min,valore=x"):
        try:
            parse_criterion(bad)
        except Refused:
            continue
        raise AssertionError(bad)
    assert chat_name("QSA", "confuso", 17) == "qsa-local-confuso.json" and chat_name("QSA", "confuso", 23) == "qsa-local-confuso-s23.json"
    assert signature({"out": "modelli/a", "args": ["--only", "qsa", "--personas", "p", "--seed", "17"]}) == ("a", "QSA", "p", 17)
    assert folder("qwen3.8:27B", "off", "v5-x") == "qwen3.8_27B-off-x-v5-x"
    print("self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
