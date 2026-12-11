"""Round history of the Modifiche page (#1187): one step per detected round, not just v1 and v2.

The fixtures are minimal decision folders; no database and no model call.
"""
import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location("experiment_rows_rounds", SCRIPTS / "experiment_rows.py")
rows = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rows)


def write(folder: Path, name: str, grid: float) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(
        json.dumps({"turns": [{"role": "assistant", "grid": {"G1": grid}, "blockers": []}]}), encoding="utf-8")


def four_rounds(dec: Path) -> None:
    write(dec / "g-off", "qsa-local-a.json", 1.0)
    write(dec / "g-off-x-v2", "qsa-local-a.json", 2.0)
    write(dec / "g-off-x-v3", "qsa-local-a.json", 2.5)
    write(dec / "g-off-x-v4-base", "qsa-local-a.json", 3.0)
    write(dec / "g-off-x-v4-nofollowup", "qsa-local-a.json", 0.0)


def test_history_has_one_step_per_round_and_uses_the_base_folder(tmp_path):
    dec = tmp_path / "decisioni"
    four_rounds(dec)
    steps = rows.storia_giri([], decisions_dir=str(dec))
    assert [s["id"] for s in steps] == ["v1", "v2", "v3", "v4"]
    assert [s["chat_comuni"] for s in steps] == [1, 1, 1, 1]
    assert [s["assoluto"] for s in steps] == [33.3, 66.7, 83.3, 100.0]
    assert steps[1]["dettagli_varianti"][0]["punteggi"] == {"v1": 33.3, "v2": 66.7}


def test_a_round_without_common_chats_is_shown_empty(tmp_path):
    dec = tmp_path / "decisioni"
    write(dec / "g-off", "qsa-local-a.json", 1.0)
    write(dec / "g-off-x-v2", "qsa-local-a.json", 2.0)
    write(dec / "g-off-x-v3", "altro.json", 2.5)
    write(dec / "g-off-x-v4-base", "altro.json", 3.0)
    steps = rows.storia_giri([], decisions_dir=str(dec))
    v3 = next(s for s in steps if s["id"] == "v3")
    assert v3["chat_comuni"] == 0 and v3["varianti_comuni"] == 0
    assert v3["assoluto"] is None and v3["bloccanti"] is None and v3["rotte_grave"] is None
    v4 = next(s for s in steps if s["id"] == "v4")
    assert v4["chat_comuni"] == 1 and v4["assoluto"] == 100.0


def test_changes_go_to_their_round_by_giro_then_folder_then_date(tmp_path):
    dec = tmp_path / "decisioni"
    four_rounds(dec)
    specs = [
        {"id": "by-giro", "titolo": "Per giro", "giro": "v3", "verdetto": "funziona", "esito": {"stato": "promossa"}},
        {"id": "by-folder", "titolo": "Per cartella", "coppie": [{"prima": "g-off", "dopo": "g-off-x-v2"}],
         "verdetto": "non_funziona", "esito": {"stato": "archiviata"}},
        {"id": "by-date", "titolo": "Per data", "data": "2026-12-07", "verdetto": "parziale",
         "esito": {"stato": "in_prova"}},
    ]
    steps = {s["id"]: s for s in rows.storia_giri(specs, decisions_dir=str(dec))}
    assert steps["v1"]["modifiche"] == []
    assert {m["id"] for m in steps["v2"]["modifiche"]} == {"by-folder", "by-date"}
    assert steps["v3"]["modifiche"] == [
        {"id": "by-giro", "titolo": "Per giro", "verdetto": "funziona", "risultato_provvisorio": None, "fase": None,
         "esito": "promossa"}]
    assert steps["v4"]["modifiche"] == []
