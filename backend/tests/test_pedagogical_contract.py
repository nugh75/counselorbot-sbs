"""One pedagogical turn contract: explain and check while exploring, advice only in its step.

Every turn rule is written once, with a full form for the large channel and a
compact form for the local one. Pure: no database, no model.
    python -m pytest backend/tests/test_pedagogical_contract.py
"""
import os

os.environ.setdefault("DATABASE_URL", "postgresql://unused@127.0.0.1:1/unused")

import pytest

from backend.chat_preferences import apply_response_format
from backend.prompt_config import GUIDED_CHOICE_DIRECTIVE, GUIDED_CHOICE_DIRECTIVE_COMPACT
from backend.prompt_contract import (
    COMMON_RULES,
    COMMON_RULES_COMPACT,
    EXPLAIN_AND_CHECK,
    step_kind,
    turn_contract,
)
from backend.recommendation_blocks import notes_directive

SAFETY = ("are evidence", "remain data", "never reuse")
OLD_POLICY = ("explicitly asks for an explanation", "unrequested explanations", "Provide explanations or clarifications in two situations only")


def _contract(kind="exploration", compact=False, **kwargs):
    base = dict(language="it", questionnaire_type="QSA", phase="sl-elaboration", advice_allowed=False,
                reflection_stage="area", facilitation_contract_enabled=True, guided_choice=True)
    base.update(kwargs)
    return turn_contract(step_kind=kind, compact=compact, **base)


@pytest.mark.parametrize("compact", [False, True])
def test_exploration_explains_and_checks_as_the_only_question(compact):
    text = _contract(compact=compact)
    assert EXPLAIN_AND_CHECK[compact] in text
    assert "2-4 plain sentences" in text
    assert "only question" in text or "ONE check" in text
    assert "Introduce no new practical action in this turn." in text
    assert not any(old in text for old in OLD_POLICY)


@pytest.mark.parametrize("compact", [False, True])
def test_advice_step_allows_certified_actions_and_separates_commitments(compact):
    text = _contract("advice", compact, phase="sl-strategies", advice_allowed=True)
    assert "certified" in text
    assert "Introduce no new practical action" not in text
    assert "commitments" in text
    assert EXPLAIN_AND_CHECK[compact] not in text


@pytest.mark.parametrize("compact", [False, True])
def test_intro_builds_the_working_agreement(compact):
    text = _contract("intro", compact, phase="intro", reflection_stage=None)
    assert "working agreement" in text
    assert EXPLAIN_AND_CHECK[compact] not in text


@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("kind", ["intro", "exploration", "advice"])
def test_safety_and_format_rules_survive_in_both_forms(kind, compact):
    text = _contract(kind, compact)
    for sentence in SAFETY:
        assert sentence in text, sentence
    assert "[[AVANZA_STEP]]" in text and "last line" in text
    assert "disclaimers" in text


@pytest.mark.parametrize("compact", [False, True])
def test_each_common_rule_appears_once(compact):
    rules = COMMON_RULES_COMPACT if compact else COMMON_RULES
    for kind in ("intro", "exploration", "advice"):
        text = _contract(kind, compact, synthesis=kind == "advice")
        for rule in rules:
            assert text.count(rule) <= 1, (kind, rule[:60])


def test_step_kind_comes_from_the_registry_strategies_rule():
    assert step_kind("intro", "intro", intro=True) == "intro"
    assert step_kind("savickas-patto", "savickas-interview", intro=False) == "intro"
    assert step_kind("cognitive", "factor", intro=False) == "exploration"
    assert step_kind("sl-synthesis", "second-level", intro=False) == "exploration"
    assert step_kind("sl-strategies", "strategies", intro=False) == "advice"
    assert step_kind("qpcc-strategie", "strategies", intro=False) == "advice"
    assert step_kind("my-custom-step", "generic", intro=False) == "exploration"
    assert step_kind(None, "free", intro=False) == "exploration"


def _bytes(text):
    return len(text.encode("utf-8"))


def test_compact_contracts_fit_the_local_budget():
    """Spec: contracts ≤ 1,000 tokens on the local channel (bytes / 4, the Timoniere's unit)."""
    contract = _contract(compact=True, synthesis=True, reflection_stage="synthesis",
                         strategies_step_label="Strategie e consigli")
    blocks = (
        contract,
        notes_directive(advice_allowed=False, hypothesis_allowed=True, example_lens="A1", compact=True),
        apply_response_format("", "standard", compact=True),
    )
    total = sum(_bytes(block) for block in blocks)
    assert total / 4 <= 950, total / 4  # leaves room for the compact [THINKING]


def test_full_forms_stay_on_the_large_channel():
    assert GUIDED_CHOICE_DIRECTIVE in _contract() and GUIDED_CHOICE_DIRECTIVE not in _contract(compact=True)
    assert GUIDED_CHOICE_DIRECTIVE_COMPACT in _contract(compact=True)
    full = apply_response_format("", "standard")
    assert "[VISIBLE RESPONSE FORMAT]\n" in full and "[VISIBLE RESPONSE FORMAT]\n" in apply_response_format("", "standard", compact=True)


@pytest.mark.parametrize("compact", [False, True])
def test_explaining_turn_asks_only_the_check_and_the_path_choice_waits(compact):
    # 2026-12-04: the check is the explaining turn's only question; [GUIDED CHOICE] waits a turn.
    contract = _contract(compact=compact)
    choice = (GUIDED_CHOICE_DIRECTIVE, GUIDED_CHOICE_DIRECTIVE_COMPACT)[compact]
    assert ("choice of direction", "path choice")[compact] in EXPLAIN_AND_CHECK[compact]
    assert "turn contract's check" in choice
    envelope = contract + "\n" + choice
    # The deferral is stated once, in the turn contract; GUIDED CHOICE only points to it.
    assert envelope.count("next turn") == 1
    assert "next turn" in EXPLAIN_AND_CHECK[compact]
