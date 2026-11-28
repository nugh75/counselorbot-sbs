"""Shared prompt directives have one home in the assembled envelope (#57).

The common rules (question budget, visible format, explanations policy,
meta-disclaimers, no unsolicited theory) are stated once, in the turn contract.
The phase contracts add only what is specific to the phase. Language, advice
permissions and private output formats remain present.

Uses an isolated rolled-back schema; no model is called.

    python -m pytest backend/tests/test_shared_directives_57.py
"""
import pytest

from backend import chat_logic, models, schemas
from backend.prompt_audit import build_prompt_audit
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.prompt_contract import COMMON_RULES, OPEN_PROMPTS
from backend.prompt_health import _all_turns
from backend.tests.artifact_database import artifact_session

INSTRUMENTS = (
    "QSA", "QSAr", "ZTPI", "SAVICKAS", "QPCS", "QPCC", "QAP", "IDEA",
    "EVENTO_STUDIO", "EVENTO_PROFESSIONALE", "OBIETTIVO_STUDIO", "OBIETTIVO_DOCENZA",
)
LANGUAGES = ("it", "en", "es", "fr", "de", "sv")
LANGUAGE_NAMES = {
    "it": "Italian (italiano)", "en": "English (English)", "es": "Spanish (español)",
    "fr": "French (français)", "de": "German (Deutsch)", "sv": "Swedish (svenska)",
}


@pytest.fixture(scope="module")
def database():
    with artifact_session() as db:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            db.add(models.Config(key=definition["key"], value=definition.get("default") or ""))
        db.flush()
        for instrument in INSTRUMENTS:
            chat_logic._ensure_questionnaire_guided_steps(db, instrument)
        db.flush()
        yield db


def _assemble(db, payload, language):
    request = schemas.PromptAuditRequest(
        language=language, include_knowledge=False, include_history=False, **payload,
    )
    envelope = build_prompt_audit(db, request)["envelope"]
    return envelope["system_prompt_final"] + "\n\n" + envelope["full_message"]


def _entry_turns(db):
    return [(label, payload) for label, payload in _all_turns(db) if label.endswith(" · entry")]


def test_every_common_rule_appears_at_most_once(database):
    turns = _entry_turns(database)
    assert len(turns) >= 40
    open_rule = OPEN_PROMPTS.strip()
    always_present = [rule for rule in COMMON_RULES if rule != open_rule]
    for label, payload in turns:
        envelope = _assemble(database, payload, "it")
        for rule in always_present:
            assert envelope.count(rule) == 1, (
                f"{label}: common rule appears {envelope.count(rule)} times: {rule[:70]!r}")
        # The open-prompts rule yields to the profile-description contract.
        assert envelope.count(open_rule) <= 1, label


def test_language_directive_is_present_once_in_every_selected_language(database):
    turns = dict(_entry_turns(database))
    payload = turns["QSA · cognitive · entry"]
    for language in LANGUAGES:
        envelope = _assemble(database, payload, language)
        assert envelope.count("[LANGUAGE]") == 1
        assert f"Response language: {language}." in envelope
        assert LANGUAGE_NAMES[language] in envelope


def test_advice_permissions_are_preserved(database):
    turns = dict(_entry_turns(database))
    analysis = _assemble(database, turns["QSA · cognitive · entry"], "it")
    strategies = _assemble(database, turns["QSA · sl-strategies · entry"], "it")
    assert "Introduce no new practical action in this turn." in analysis
    assert "Offer new practical actions only from the certified candidates supplied" not in analysis
    assert "Offer new practical actions only from the certified candidates supplied" in strategies


def test_private_formats_and_step_marker_stay_in_the_envelope(database):
    turns = dict(_entry_turns(database))
    envelope = _assemble(database, turns["QSA · cognitive · entry"], "it")
    assert "[SESSION NOTES]" in envelope
    assert "recommendations" in envelope
    assert "[[AVANZA_STEP]]" in envelope
