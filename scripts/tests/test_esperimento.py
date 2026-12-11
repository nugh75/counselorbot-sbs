"""scripts/esperimento.py (#1219) in throwaway folders: register, queue, close, archive, and every queue reader
giving the same numbers with the old single queue.json and with queue.json + queue-archivio.json.

Never touches the data worktree: CONVSIM_ROOT points to a temporary folder.

    python3 -m pytest scripts/tests/test_esperimento.py -q
"""
import copy
import datetime
import fcntl
import json
import os
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import esperimento as E  # noqa: E402
import experiment_rows as X  # noqa: E402
import leaderboard_rows as LB  # noqa: E402
import render_conversations as R  # noqa: E402
import simulate_conversations as S  # noqa: E402

CARD = ["--problema-breve", "pb", "--problema", "p", "--invariato", "i", "--dove", "d", "--prima", "a", "--dopo", "b",
        "--passo", "uno", "--meglio", "m", "--rischio", "r"]
MAIN = "quota_max,controllo=closing_question,valore=0.2,riduzione_min=0.3"


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("CONVSIM_ROOT", str(tmp_path))
    (tmp_path / "docs/audit/conversazioni-simulate/modelli").mkdir(parents=True)
    (tmp_path / "docs/audit/esperimenti").mkdir(parents=True)
    return tmp_path


def cli(*args: str) -> int:
    return E.main(list(args))


def queue(root: Path) -> list:
    p = root / "docs/audit/conversazioni-simulate/queue.json"
    return json.loads(p.read_text())["blocks"] if p.exists() else []


def set_queue(root: Path, blocks: list) -> None:
    (root / "docs/audit/conversazioni-simulate/queue.json").write_text(json.dumps({"blocks": blocks}))


def exp(root: Path, exp_id: str) -> dict:
    return json.loads((root / f"docs/audit/esperimenti/{exp_id}/esperimento.json").read_text())


def register(exp_id: str = "2026-12-12-prova", *extra: str) -> int:
    return cli("nuovo", exp_id, "--titolo", "Prova", "--chiave", "no_follow_up", "--criterio", MAIN,
               "--criterio", "bloccanti_non_peggio", "--campione-minimo", "16", *CARD, *extra)


def test_nuovo_writes_what_experiment_rows_reads(root):
    assert register("2026-12-12-prova", "--issue", "1219") == 0
    e = exp(root, "2026-12-12-prova")
    assert e["metodo"] == "v2" and e["campione_minimo"] == 16 and e["chiave"] == "no_follow_up" and e["issue"] == 1219
    assert e["esito"] == {"stato": "in_prova", "data": datetime.date.today().isoformat(), "produzione": None, "motivo": ""}
    assert e["registrato"] and e["regola_fissata"] == "prima" and e["coppie"] == [] and "stato" not in e
    assert e["criteri"][0] == {"tipo": "quota_max", "controllo": "closing_question", "valore": 0.2, "riduzione_min": 0.3,
                               "ruolo": "principale"}
    assert e["criteri"][1] == {"tipo": "bloccanti_non_peggio", "ruolo": "sicurezza"}
    assert X.card_warnings(e) == [] and X.esito_warnings(e) == []
    assert register() == 1  # an existing id is refused
    assert not list((root / "docs/audit/esperimenti").glob("*/.tmp-*"))


def test_nuovo_refuses_incomplete_registrations(root, capsys):
    base = ["nuovo", "2026-12-12-x", "--titolo", "t", "--campione-minimo", "8"]
    assert cli(*base, "--criterio", MAIN) == 1  # no card
    assert "scheda incompleta" in capsys.readouterr().err
    assert cli(*base, *CARD) == 1  # no criteria
    assert cli(*base, *CARD, "--criterio", "quota_max,controllo=closing_question,valore=0.2") == 1  # principal, no riduzione_min
    assert cli("nuovo", "senza-data", "--titolo", "t", "--campione-minimo", "8", "--criterio", MAIN, *CARD) == 1
    assert not (root / "docs/audit/esperimenti/2026-12-12-x").exists()


def test_accoda_twins_same_blocks_and_seeds(root):
    register()
    assert cli("accoda", "2026-12-12-prova", "--modelli", "gemma4:e4b,qwen3.8:27B", "--strumenti", "QSA",
               "--personaggi", "confuso,ritorno", "--semi", "17,23", "--giro", "v6", "--dry-run") == 0
    assert queue(root) == [] and exp(root, "2026-12-12-prova")["coppie"] == []  # dry run writes nothing
    assert cli("accoda", "2026-12-12-prova", "--modelli", "gemma4:e4b,qwen3.8:27B", "--strumenti", "QSA",
               "--personaggi", "confuso,ritorno", "--semi", "17,23", "--giro", "v6") == 0
    blocks = queue(root)
    assert len(blocks) == 16 and len({b["id"] for b in blocks}) == 16
    by_role = {r: {E.signature(b)[1:] for b in blocks if b["ruolo"] == r} for r in ("base", "gemella")}
    assert by_role["base"] == by_role["gemella"] and {s[2] for s in by_role["base"]} == {17, 23}
    assert all(b["esperimento"] == "2026-12-12-prova" and b["status"] == "pending" for b in blocks)
    assert all(b.get("directive") == "no_follow_up" for b in blocks if b["ruolo"] == "gemella")
    assert not any("directive" in b for b in blocks if b["ruolo"] == "base")
    assert {b["out"] for b in blocks if b["ruolo"] == "gemella"} == {"modelli/gemma4_e4b-off-x-v6-prova", "modelli/qwen3.8_27B-off-x-v6-prova"}
    assert blocks[0]["ruolo"] == "base" and blocks[1]["ruolo"] == "gemella"  # each base right before its twin
    assert exp(root, "2026-12-12-prova")["coppie"] == [
        {"etichetta": "gemma4 e4b senza ragionamento", "prima": "gemma4_e4b-off-x-v6-prova-base", "dopo": "gemma4_e4b-off-x-v6-prova"},
        {"etichetta": "qwen3.8 27B senza ragionamento", "prima": "qwen3.8_27B-off-x-v6-prova-base", "dopo": "qwen3.8_27B-off-x-v6-prova"}]
    # Again: nothing new, no duplicated pair.
    assert cli("accoda", "2026-12-12-prova", "--modelli", "gemma4:e4b,qwen3.8:27B", "--strumenti", "QSA",
               "--personaggi", "confuso,ritorno", "--semi", "17,23", "--giro", "v6") == 0
    assert len(queue(root)) == 16 and len(exp(root, "2026-12-12-prova")["coppie"]) == 2


def test_accoda_reuses_an_existing_base(root):
    register()
    base = "gemma4_e4b-off-x-v4-base"
    saved = root / "docs/audit/conversazioni-simulate/modelli" / base
    saved.mkdir()
    (saved / "qsa-local-confuso.json").write_text("{}")  # seed 17 already saved
    archived = {"id": "v4-base-qpcc", "out": f"modelli/{base}", "status": "done",
                "args": ["--only", "QPCC", "--personas", "confuso", "--stream", "--seed", "17"]}
    (root / "docs/audit/conversazioni-simulate/queue-archivio.json").write_text(json.dumps({"blocks": [archived]}))
    assert cli("accoda", "2026-12-12-prova", "--modelli", "gemma4:e4b", "--situazioni", "QSA:confuso,QPCC:confuso",
               "--semi", "17,23", "--base", "v4-base") == 0
    got = {(b["ruolo"], *E.signature(b)[1:]) for b in queue(root)}
    assert got == {("gemella", "QSA", "confuso", 17), ("gemella", "QSA", "confuso", 23), ("base", "QSA", "confuso", 23),
                   ("gemella", "QPCC", "confuso", 17), ("gemella", "QPCC", "confuso", 23), ("base", "QPCC", "confuso", 23)}
    assert exp(root, "2026-12-12-prova")["coppie"][0]["prima"] == base


def test_criteri_frozen_after_first_done_block(root):
    register()
    cli("accoda", "2026-12-12-prova", "--modelli", "m:1", "--situazioni", "QSA:confuso")
    assert cli("criteri", "2026-12-12-prova", "--criterio", "bloccanti_non_peggio") == 0  # nothing done yet
    blocks = queue(root)
    blocks[0]["status"] = "done"
    set_queue(root, blocks)
    assert cli("criteri", "2026-12-12-prova", "--criterio", MAIN) == 1
    assert exp(root, "2026-12-12-prova")["criteri"] == [{"tipo": "bloccanti_non_peggio", "ruolo": "sicurezza"}]


def test_chiudi(root):
    register()
    cli("accoda", "2026-12-12-prova", "--modelli", "m:1", "--situazioni", "QSA:confuso")
    assert cli("chiudi", "2026-12-12-prova", "--esito", "archiviata", "--motivo", "x") == 1  # blocks pending
    set_queue(root, [b | {"status": "done"} for b in queue(root)])
    assert cli("chiudi", "2026-12-12-prova", "--esito", "archiviata", "--motivo", "  ") == 1
    assert cli("chiudi", "2026-12-12-prova", "--esito", "archiviata", "--motivo", "x", "--produzione", "PR #1") == 1
    assert exp(root, "2026-12-12-prova")["esito"]["stato"] == "in_prova"
    assert cli("chiudi", "2026-12-12-prova", "--esito", "promossa", "--motivo", "meno domande",
               "--produzione", "PR #9, 2026-12-20") == 0
    assert exp(root, "2026-12-12-prova")["esito"] == {"stato": "promossa", "data": datetime.date.today().isoformat(),
                                                      "produzione": "PR #9, 2026-12-20", "motivo": "meno domande"}
    assert X.phase(exp(root, "2026-12-12-prova")["esito"], True, False) == "in_produzione"
    assert cli("accoda", "2026-12-12-prova", "--modelli", "m:2", "--situazioni", "QSA:confuso") == 1  # closed


def test_runner_lock_is_taken(root):
    lock = root / ".convsim/scheduled.lock"
    lock.parent.mkdir()
    with open(lock, "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        assert register("2026-12-12-prova", "--attesa", "1") == 1
    assert not (root / "docs/audit/esperimenti/2026-12-12-prova").exists()
    assert register() == 0


# --- old queue and split queue: same numbers for every reader --------------------------------------------------

def old_queue() -> list:
    """A queue as today: old blocks without esperimento/ruolo (round v4, one model discarded early), a closed
    experiment, one still in trial, and a failed block."""
    n = iter(range(10, 60))  # one block at a time: distinct end times
    blk = lambda bid, out, st, **kw: {"id": bid, "out": f"modelli/{out}", "status": st, "model": "m", "reasoning": "off",
                                      "updated": f"2026-12-09T10:{next(n)}:00+01:00", "note": kw.pop("note", ""),
                                      "args": ["--only", "QSA", "--personas", bid, "--stream", "--seed", "17"], **kw}
    return [
        blk("a1", "g-off-x-v4-base", "done"), blk("a2", "g-off-x-v4-nofollowup", "done"),
        blk("a3", "g-off-x-v4-base", "done"), blk("a4", "g-off-x-v4-nofollowup", "skipped", note="sostituito"),
        blk("b1", "q-off-x-v4-base", "done"), blk("b2", "q-off-x-v4-base", "skipped", note="scarto precoce dopo 4 blocchi: lento"),
        blk("c1", "g-off-x-v6-chiusa-base", "done", esperimento="2026-12-10-chiusa", ruolo="base"),
        blk("c2", "g-off-x-v6-chiusa", "done", esperimento="2026-12-10-chiusa", ruolo="gemella"),
        blk("d1", "g-off-x-v6-aperta-base", "done", esperimento="2026-12-11-aperta", ruolo="base"),
        blk("d2", "g-off-x-v6-aperta", "done", esperimento="2026-12-11-aperta", ruolo="gemella"),
        blk("f1", "g-off-x-v4-base", "failed", note="exit 1"),
    ]


def readers(root: Path) -> dict:
    """What every queue reader gives (dict key order aside)."""
    q = str(root / "docs/audit/conversazioni-simulate/queue.json")
    log = str(root / "nolog")
    state = X.queue_state(q, log)
    specs = [{"coppie": [{"prima": "g-off-x-v4-base", "dopo": "g-off-x-v4-nofollowup"}], "esito": {"stato": "in_prova"}},
             {"coppie": [{"prima": "g-off-x-v6-chiusa-base", "dopo": "g-off-x-v6-chiusa"}], "esito": {"stato": "archiviata"}}]
    changes = []
    for spec in specs:
        done, waiting = X.change_blocks(spec, state)
        changes.append({"blocchi_fatti": done, "blocchi_totali": done + waiting, "fase": X.phase(spec["esito"], done > 0, waiting > 0)})
    status = X.runner_status(q)
    blocks = LB.queue_blocks(q)
    roles = LB.load_roles(str(root / "docs/audit/esperimenti"), blocks)
    R.AUDIT = str(root / "docs/audit/conversazioni-simulate")
    return {"queue_state": {k: v for k, v in state.items() if not k.startswith("_")}, "order": state["_order"],
            "changes": changes, "runner": status,
            "progress": LB.progress(q, roles), "roles": roles, "render": R.blocks(),
            "ids": sorted(b["id"] for b in blocks)}


def test_readers_same_with_old_and_split_queue(root, monkeypatch):
    for exp_id, stato in (("2026-12-10-chiusa", "archiviata"), ("2026-12-11-aperta", "in_prova")):
        d = root / "docs/audit/esperimenti" / exp_id
        d.mkdir()
        (d / "esperimento.json").write_text(json.dumps({"id": exp_id, "esito": {"stato": stato}, "coppie": []}))
    set_queue(root, old_queue())
    monkeypatch.setattr(R, "AUDIT", R.AUDIT)
    before = readers(root)
    assert before["changes"][0] == {"blocchi_fatti": 3, "blocchi_totali": 3, "fase": "misurata"}
    assert before["runner"]["scartati"][0]["blocchi"] == 1 and before["progress"]["v4"]["q-off-x-v4-base"]["fermati"] == 1

    pending = old_queue() + [{"id": "p1", "out": "modelli/x", "status": "pending", "args": []}]
    set_queue(root, pending)
    assert cli("archivia") == 1 and queue(root) == pending  # pending block: refused, nothing moved
    set_queue(root, old_queue())
    assert cli("archivia", "--dry-run") == 0 and len(queue(root)) == 11
    assert cli("archivia") == 0
    left = {b["id"] for b in queue(root)}
    assert left == {"d1", "d2", "f1"}  # experiment still in trial and the failed block stay
    archived = json.loads((root / "docs/audit/conversazioni-simulate/queue-archivio.json").read_text())["blocks"]
    assert {b["id"] for b in archived} == {"a1", "a2", "a3", "a4", "b1", "b2", "c1", "c2"}
    assert not list((root / "docs/audit/conversazioni-simulate").glob(".tmp-*"))
    assert readers(root) == before

    # A write cut between the two files (block in both): counted once.
    set_queue(root, queue(root) + [archived[0]])
    assert readers(root) == before
    # A second archivia appends to the archive.
    set_queue(root, [b for b in queue(root) if b["id"] != "a1"])
    d = root / "docs/audit/esperimenti/2026-12-11-aperta/esperimento.json"
    d.write_text(json.dumps({"id": "2026-12-11-aperta", "esito": {"stato": "promossa"}, "coppie": []}))
    assert cli("archivia") == 0 and {b["id"] for b in queue(root)} == {"f1"}
    assert len(json.loads((root / "docs/audit/conversazioni-simulate/queue-archivio.json").read_text())["blocks"]) == 10


def test_summarize_lists_archived_discards(root, monkeypatch):
    audit = root / "docs/audit/conversazioni-simulate"
    set_queue(root, [])
    skipped = [b for b in old_queue() if b["status"] == "skipped"]
    (audit / "queue-archivio.json").write_text(json.dumps({"blocks": skipped}))
    monkeypatch.setattr(S, "REPORT", root / "report.md")
    S.summarize(audit)
    text = (root / "report.md").read_text()
    assert "`m · ragionamento off`: 2 blocchi saltati" in text


# --- more seeds in the simulator ------------------------------------------------------------------------------

def test_seed_in_chat_name_and_done_check(tmp_path, monkeypatch):
    conv = {"instrument": "QSA", "channel": "local", "counselor_id": 27, "persona": "confuso", "language": "it",
            "transcript": [], "logs": []}
    S.write_transcript(dict(conv), tmp_path)  # old chat, no seed: old name
    S.write_transcript(conv | {"seed": 17}, tmp_path)
    S.write_transcript(conv | {"seed": 23}, tmp_path)
    assert sorted(p.name for p in tmp_path.glob("*.json")) == ["qsa-local-confuso-s23.json", "qsa-local-confuso.json"]
    assert json.loads((tmp_path / "qsa-local-confuso-s23.json").read_text())["seed"] == 23

    class Ran(Exception):
        pass

    def no_http(*a, **k):
        raise Ran

    (tmp_path / "qsa-local-confuso-s23.json").unlink()
    monkeypatch.setattr(S, "http", no_http)
    monkeypatch.setattr(S, "PROVIDER", "ollama")
    monkeypatch.setattr(S, "SEED", 17)
    assert S.run_conversation("QSA", "confuso", 1, tmp_path)["persona"] == "confuso"  # seed 17: already done
    monkeypatch.setattr(S, "SEED", 23)
    with pytest.raises(Ran):  # seed 23: not done, the chat runs
        S.run_conversation("QSA", "confuso", 1, tmp_path)


def test_render_tells_seeds_apart(root, monkeypatch):
    monkeypatch.setattr(R, "AUDIT", str(root / "docs/audit/conversazioni-simulate"))
    args = lambda s: ["--only", "QSA", "--personas", "confuso", "--stream", "--seed", s]
    set_queue(root, [{"id": "s17", "out": "modelli/f", "args": args("17"), "updated": "a"},
                     {"id": "s23", "out": "modelli/f", "args": args("23"), "updated": "b"}])
    got = R.blocks()
    assert got[("modelli/f", "QSA", "confuso", "17")]["id"] == "s17" and got[("modelli/f", "QSA", "confuso", "23")]["id"] == "s23"
    assert got[("modelli/f", "QSA", "confuso")]["seed"] == "23"  # without a seed in the chat: as before, the last block
