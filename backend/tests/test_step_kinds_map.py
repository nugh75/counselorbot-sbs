"""The static step-kind map used by scripts/experiment_rows.py stays in sync.

experiment_rows.py runs on the host with the system python (the simulation cron,
no sqlalchemy), so it cannot import the backend and reads scripts/step_kinds.json
instead. This test recomputes every step kind with backend.prompt_contract.step_kind
and fails when the map diverges, so the two can drift only through a red CI.
    python -m pytest backend/tests/test_step_kinds_map.py
"""
import json
import os
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql://unused@127.0.0.1:1/unused")

from backend import prompt_config  # noqa: E402
from backend.prompt_config import GUIDED_PHASE_ALIASES, WELCOME_PHASE_IDS  # noqa: E402
from backend.prompt_contract import step_kind  # noqa: E402
from backend.prompt_factory_alignment import STEP_LIST_NAMES  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MAP = json.loads((ROOT / "scripts/step_kinds.json").read_text())


def _steps() -> set[str]:
    ids = {step["id"] for name in STEP_LIST_NAMES for step in getattr(prompt_config, name)}
    return ids | set(GUIDED_PHASE_ALIASES)


def _expected(step: str) -> str:
    return step_kind(step, None, intro=step in WELCOME_PHASE_IDS)


def test_map_covers_every_step_with_the_registry_kind():
    for step in sorted(_steps()):
        assert MAP.get(step) == _expected(step), f"{step}: map={MAP.get(step)!r} step_kind={_expected(step)!r}"


def test_map_has_no_stale_or_unknown_entries():
    unknown = sorted(set(MAP) - _steps())
    assert not unknown, unknown
    for step, kind in MAP.items():
        assert kind in ("intro", "exploration", "advice"), step
        assert kind == _expected(step), step
