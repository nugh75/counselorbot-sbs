"""Round recognition for the research pages (#1178): a round is read from the folder suffix, so v4 works now
and a future v5 needs no code change."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "leaderboard_rows.py"
_spec = importlib.util.spec_from_file_location("leaderboard_rounds", SCRIPT)
rows = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rows)


def test_round_is_read_from_the_suffix_not_a_numbered_list():
    assert rows.giro(None) == "v1"
    assert rows.giro("v2") == "v2"
    assert rows.giro("v3-ripresa") == "v3-ripresa"
    assert rows.giro("v4-nofollowup") == "v4"
    assert rows.giro("v5-qualunque") == "v5"
    assert rows.giro("base") is None


def test_round_entries_show_v4_and_unknown_rounds_without_code():
    # v99 is not in scripts/leaderboard_giri.json: it gets the default card, no code change needed.
    done = {"v4": {"g-x-v4-base": {"fatti": 1, "previsti": 2, "fermati": 0, "motivo": ""}}, "v99": {}}
    entries = rows.round_entries(done)
    assert [entry["id"] for entry in entries] == ["v99", "v4", "v2", "v1"]
    assert entries[1]["titolo"].startswith("Giro v4")
    assert entries[1]["avanzamento"]["g-x-v4-base"]["fatti"] == 1
    assert entries[0]["titolo"] == "Giro v99"
