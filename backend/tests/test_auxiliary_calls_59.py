"""Separate measurement of the auxiliary model calls of one chat turn (#59).

The four calls a turn can make are counted apart: the main reply, the thread
guard, the skill router and the generative reduction of a synthesis. A fake
model client sits where the code calls a provider, records each call and its
input/output tokens, and returns fixed text: no provider is reached and no cost
is paid. Real latency is not measured here (see
docs/prompting/auxiliary-calls-59.md for the command that measures it later).

    python -m pytest backend/tests/test_auxiliary_calls_59.py
"""
import json
import os

import pytest

os.environ.setdefault("SESSION_MEMORY_DIR", "/tmp/counselorbot-test-memory")

from backend import chat_logic, models, thread_guard
from backend.ai_service import AIService
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.journey_context import journey_context, transcript_chunks
from backend.model_context import estimate_tokens
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.prompt_health import _all_turns
from backend.skills_seed import SEEDED_INSTRUMENTS, seed_skills
from backend.tests.artifact_database import artifact_session

INSTRUMENTS = (
    "QSA", "QSAr", "ZTPI", "SAVICKAS", "QPCS", "QPCC", "QAP", "IDEA",
    "EVENTO_STUDIO", "EVENTO_PROFESSIONALE", "OBIETTIVO_STUDIO", "OBIETTIVO_DOCENZA",
)
LANGUAGES = ("it", "en", "es", "fr", "de", "sv")
FIXED_REPLY = "Risposta fissa di prova."
FIXED_VERDICT = json.dumps({
    "on_thread": {"ok": True}, "question_fit": {"ok": True},
    "advice_grounded": {"ok": True}, "interpretation_open": {"ok": True},
})


class RecordingService(AIService):
    """A provider-shaped fake: records calls, returns fixed text, reaches nothing."""

    def __init__(self, db):
        super().__init__(db)
        self.config.update(
            active_provider="ollama", model_name="fake-local", ai_fallback_targets="[]",
        )
        self.calls = []

    def _record(self, category, user_message, system_prompt, history=None):
        history_text = "".join((item or {}).get("content", "") for item in (history or []))
        prompt = "\n\n".join(part for part in (system_prompt, user_message, history_text) if part)
        self.calls.append({
            "category": category,
            "input_tokens": estimate_tokens(prompt),
            "output_tokens": estimate_tokens(FIXED_REPLY),
        })

    def call_model(self, provider, model, user_message, system_prompt, max_tokens=None, json_mode=False):
        self._record("router", user_message, system_prompt)
        return '["approved-strategies"]'

    def get_response(self, user_message, system_prompt, mode, conversation_summary="",
                     max_tokens=None, provider=None, model=None, history=None, json_mode=False):
        self._record("main", user_message, system_prompt, history)
        return FIXED_REPLY

    def stream_response(self, user_message, system_prompt, mode, conversation_summary="",
                        max_tokens=None, provider=None, model=None, history=None, json_mode=False):
        self._record("main", user_message, system_prompt, history)
        yield {"type": "content", "text": FIXED_REPLY}


def _tokens_by_category(calls):
    totals = {}
    for call in calls:
        bucket = totals.setdefault(call["category"], {"calls": 0, "input": 0, "output": 0})
        bucket["calls"] += 1
        bucket["input"] += call["input_tokens"]
        bucket["output"] += call["output_tokens"]
    return totals


@pytest.fixture(scope="module")
def database():
    with artifact_session() as db:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            db.add(models.Config(key=definition["key"], value=definition.get("default") or ""))
        db.flush()
        for instrument in INSTRUMENTS:
            chat_logic._ensure_questionnaire_guided_steps(db, instrument)
        db.flush()
        seed_skills(db)
        db.merge(models.Config(key="skills_engine_enabled", value="true"))
        db.merge(models.Config(key="skills_engine_instruments", value=json.dumps(list(SEEDED_INSTRUMENTS))))
        preset = models.ModelPreset(
            name="guard-fake", provider="ollama", model="fake-local",
            disable_thinking=True, is_active=True,
        )
        db.add(preset)
        db.flush()
        db.merge(models.Config(key=thread_guard.ENABLED_KEY, value="true"))
        db.merge(models.Config(key=thread_guard.PRESET_KEY, value=str(preset.id)))
        db.commit()
        yield db


def _first_entry_turns(db):
    first = {}
    for label, payload in _all_turns(db):
        if not label.endswith(" · entry"):
            continue
        instrument = label.split(" · ")[0]
        first.setdefault(instrument, payload)
    return first


def test_the_four_calls_are_counted_apart_per_turn(database):
    turns = _first_entry_turns(database)
    assert set(turns) == set(INSTRUMENTS)
    for instrument in INSTRUMENTS:
        payload = turns[instrument]
        for language in LANGUAGES:
            ai = RecordingService(database)
            request = ChatRequest(**payload)
            request.language = language
            request.session_id = f"aux59-{instrument}-{language}"
            prepared = prepare_chat_turn(
                database, ai, request, request.session_id, {},
                include_retrieval=False, include_history=False, create_anonymous_code=False,
            )
            # The main reply is one call.
            ai.get_response(
                prepared.full_message, prepared.system_prompt_final, request.mode,
                max_tokens=prepared.max_tokens, history=prepared.history,
            )
            # The thread guard is one call, recorded on its own client.
            guard_calls = []

            def call(**kwargs):
                guard_calls.append(estimate_tokens(kwargs["system_prompt"] + "\n\n" + kwargs["user_message"]))
                return FIXED_VERDICT

            thread_guard.evaluate(
                database, call=call, session_id=request.session_id, username="",
                questionnaire_type=prepared.questionnaire_type or "",
                step_id=request.phase, step_label=prepared.step_label or "",
                step_prompt="", language=language, advice_ids=[], candidate_ids=[],
                turn="turn-" + request.session_id,
            )
            totals = _tokens_by_category(ai.calls)
            assert totals["main"]["calls"] == 1
            assert totals["main"]["input"] > 0 and totals["main"]["output"] > 0
            assert "router" not in totals, f"{instrument}/{language}: router must not call a model"
            assert guard_calls, f"{instrument}/{language}: the guard should have been asked once"


def test_the_reduction_calls_once_per_chunk(database):
    ai = RecordingService(database)
    messages = [
        {"role": "student" if index % 2 == 0 else "counselor",
         "text": f"Frase di prova numero {index} con un dettaglio. " * 40}
        for index in range(40)
    ]
    chunks = transcript_chunks(messages, "it", max_chars=8000)
    evidence, coverage = journey_context(messages, "it", ai=ai, max_chars=8000)
    calls = [call for call in ai.calls if call["category"] == "main"]
    # One call per chunk on the first level; the fixed note collapses to one chunk.
    assert coverage == "complete"
    assert len(calls) == len(chunks)
    assert evidence.startswith(f"[Part 1/{len(chunks)}]")
    assert sum(call["input_tokens"] for call in calls) > 0


def test_the_recording_client_overrides_every_provider_entry_point():
    # The fake sits at the three places the code calls a provider, so nothing
    # below it (network client, API key, fallback) can run in this harness.
    for name in ("call_model", "get_response", "stream_response"):
        assert name in vars(RecordingService)
