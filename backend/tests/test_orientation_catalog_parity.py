"""The First steps catalog must list every tool the platform offers.

`orientation.TOOL_GROUPS` drifted from the frontend catalog once (RIASEC was
missing and the chat told a student it did not exist): this fails on the next
drift. Add an exception below only with its reason.
"""
import re
from pathlib import Path

import pytest

from backend import orientation
from backend.class_tools import GUIDED_PATH_KEYS
from backend.questionnaire_catalog import INSTRUMENT_CATALOG_DEFAULTS
from backend.questionnaire_sources import STRATEGIC_COMPETENCES_URLS

# In the orientation catalog but not a frontend questionnaire id.
ORIENTATION_ONLY = {
    "pqbl",  # personal tool with its own route (/profilo/pqbl), not a questionnaire
}
# Filled in inside CounselorBot in every language: no competenzestrategiche.it page.
IN_APP_ONLY_QUESTIONNAIRES = {"RIASEC"}


def _frontend_ids() -> set[str]:
    source = (Path(__file__).resolve().parents[2] / "frontend/src/lib/tool-catalog.ts").read_text(encoding="utf-8")
    block = re.search(r"ACTIVE_QUESTIONNAIRE_IDS[^=]*=\s*\[(.*?)\];", source, re.S).group(1)
    return set(re.findall(r"'([^']+)'", block))


def test_orientation_catalog_matches_the_frontend_catalog():
    assert set(orientation.TOOL_IDS) - ORIENTATION_ONLY == _frontend_ids()


def test_every_backend_instrument_and_guided_path_is_orientable():
    assert set(INSTRUMENT_CATALOG_DEFAULTS) | set(GUIDED_PATH_KEYS) <= set(orientation.TOOL_IDS)


def test_every_questionnaire_has_a_place_to_be_filled_in():
    questionnaires = set(orientation.TOOL_GROUPS[0][1])
    assert questionnaires == set(STRATEGIC_COMPETENCES_URLS) | IN_APP_ONLY_QUESTIONNAIRES


@pytest.mark.parametrize("language", sorted(orientation.LANGUAGE_NAMES))
def test_every_tool_has_its_texts_in_every_language(language):
    ids = set(orientation.TOOL_IDS)
    assert ids == set(orientation.TOOL_DESCRIPTIONS) == set(orientation._KEYWORDS)
    assert ids == set(orientation._TOOL_INFO[language])
    assert ids <= set(orientation._tools_named_in(orientation._PLATFORM_HELP[language]))
    # RIASEC is asked about by name and gets its own canonical explanation.
    assert orientation.fallback_analysis("RIASEC", language).reply


@pytest.mark.parametrize("message", [
    "Vorrei capire i miei interessi professionali", "I want to explore my career interests",
    "Quiero explorar mis intereses profesionales", "Je veux explorer mes intérêts professionnels",
    "Ich möchte meine beruflichen Interessen erkunden", "Jag vill utforska mina yrkesintressen",
])
def test_interest_requests_rank_riasec_in_every_language(message):
    assert "RIASEC" in orientation._rank_tools(message)


def test_a_passing_interest_does_not_rank_riasec():
    assert "RIASEC" not in orientation._rank_tools("Mi interessa studiare meglio")
