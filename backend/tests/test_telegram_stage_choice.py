"""Tappe a scelta su Telegram (F7, #1165).

Con l'interruttore `stage_choice_ui` spento (default) la tastiera del bot resta
identica a oggi (Avanti / Concludi). Con l'interruttore acceso, dopo una tappa
libera compaiono un pulsante per ogni tappa mancante piu' la sintesi; i callback
`step:go:<id>` sono accettati solo per id del blocco libero e della sintesi
dello strumento corrente. La ripresa ripropone le tappe mancanti.
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from backend import models, telegram_state
from backend.tests.artifact_database import artifact_session

TG_USER, TG_CHAT = 9501, 9502
USERNAME = "alice"
SESSION = "sess-f7"


@pytest.fixture
def db():
    with artifact_session() as session:
        session.add_all([
            models.Instrument(code="QSA", is_active=True, tool_category="assessment",
                              target_audience="student"),
            models.Instrument(code="SAVICKAS", is_active=True, tool_category="guided",
                              target_audience="student"),
        ])
        session.commit()
        yield session


@pytest.fixture
def bot():
    with patch.object(telegram_state.telegram_bot, "send_message", new=AsyncMock()) as send:
        yield send


def _enable_picker(db):
    db.add(models.Config(key="stage_choice_ui", value="true"))
    db.commit()


def _state(db, *, step_id="sl-motivation", qtype="QSA"):
    telegram_state._steps(db, qtype)  # seed the factory steps
    db.add(models.TelegramAccountLink(username=USERNAME, telegram_user_id=TG_USER,
                                      telegram_chat_id=TG_CHAT))
    row = models.TelegramConversationState(
        telegram_user_id=TG_USER, telegram_chat_id=TG_CHAT, username=USERNAME,
        state="in_step", questionnaire_type=qtype, session_id=SESSION,
        step_id=step_id, language="it",
    )
    db.add(row)
    db.commit()
    return row


def _covered(db, *phases):
    for phase in phases:
        db.add(models.Log(session_id=SESSION, action="chat_message", username=USERNAME,
                          questionnaire_type="QSA", phase=phase, details={}))
    db.commit()


def _keyboard(db, state, **kwargs):
    return telegram_state._keyboard_for(db, state, **kwargs)


def _callbacks(keyboard):
    return [button["callback_data"] for row in keyboard for button in row]


def _callback(db, data):
    return telegram_state._handle_callback(db, {
        "from": {"id": TG_USER, "language_code": "it"},
        "message": {"chat": {"id": TG_CHAT, "type": "private"}},
        "data": data,
    })


# --- Keyboard -----------------------------------------------------------------

def test_free_stage_lists_missing_and_synthesis(db):
    _enable_picker(db)
    state = _state(db)
    _covered(db, "sl-elaboration", "sl-motivation")

    keyboard = _keyboard(db, state)
    callbacks = _callbacks(keyboard)

    assert "step:go:sl-selfcontrol" in callbacks
    assert "step:go:sl-emotions" in callbacks
    assert "step:go:sl-attribution" in callbacks
    assert "step:go:sl-social" in callbacks
    assert "step:go:sl-synthesis" in callbacks
    assert "step:end" in callbacks
    # Covered and current stages are not offered; no blind "next" button.
    assert "step:go:sl-elaboration" not in callbacks
    assert "step:go:sl-motivation" not in callbacks
    assert "step:next" not in callbacks


def test_flag_off_keeps_todays_keyboard_on_a_free_stage(db):
    state = _state(db)
    keyboard = _keyboard(db, state)
    assert _callbacks(keyboard) == ["step:next", "step:end"]


def test_linear_path_keeps_todays_keyboard_with_the_flag_on(db):
    _enable_picker(db)
    state = _state(db, step_id="sav-1", qtype="SAVICKAS")
    assert _callbacks(_keyboard(db, state)) == ["step:next", "step:end"]


# --- step:go validation -------------------------------------------------------

def test_step_go_runs_a_missing_stage_of_the_same_instrument(db):
    _enable_picker(db)
    _state(db)
    with patch.object(telegram_state, "_run_step", new=AsyncMock()) as run_step:
        asyncio.run(_callback(db, "step:go:sl-emotions"))
    run_step.assert_awaited_once()
    assert run_step.await_args.args[2].id == "sl-emotions"


@pytest.mark.parametrize("data", [
    "step:go:qsar-processing",  # another instrument
    "step:go:cognitive",        # opening stage, fixed
    "step:go:unknown-step",     # not in the layout
])
def test_step_go_rejects_ids_outside_the_block(db, data):
    _enable_picker(db)
    _state(db)
    with patch.object(telegram_state, "_run_step", new=AsyncMock()) as run_step:
        asyncio.run(_callback(db, data))
    run_step.assert_not_called()


def test_step_go_is_ignored_with_the_flag_off(db):
    _state(db)
    with patch.object(telegram_state, "_run_step", new=AsyncMock()) as run_step:
        asyncio.run(_callback(db, "step:go:sl-emotions"))
    run_step.assert_not_called()


# --- Advance and resume -------------------------------------------------------

def test_advance_on_a_free_stage_opens_the_picker_instead_of_jumping(db, bot):
    _enable_picker(db)
    state = _state(db)
    _covered(db, "sl-elaboration", "sl-motivation")
    with patch.object(telegram_state, "_run_step", new=AsyncMock()) as run_step:
        asyncio.run(telegram_state._advance_step(db, state))
    run_step.assert_not_called()
    assert "step:go:sl-selfcontrol" in _callbacks(bot.await_args.kwargs["keyboard"])


def test_advance_with_the_flag_off_keeps_the_linear_order(db):
    state = _state(db)
    with patch.object(telegram_state, "_run_step", new=AsyncMock()) as run_step:
        asyncio.run(telegram_state._advance_step(db, state))
    run_step.assert_awaited_once()
    assert run_step.await_args.args[2].id == "sl-emotions"


def test_resume_restores_the_missing_stages(db, bot):
    _enable_picker(db)
    _state(db)
    _covered(db, "sl-elaboration", "sl-motivation")

    asyncio.run(_callback(db, "flow:resume"))

    callbacks = _callbacks(bot.await_args.kwargs["keyboard"])
    assert "step:go:sl-selfcontrol" in callbacks
    assert "step:go:sl-emotions" in callbacks
    assert "step:go:sl-synthesis" in callbacks
    assert "step:go:sl-elaboration" not in callbacks
