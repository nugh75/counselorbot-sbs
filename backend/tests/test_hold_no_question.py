"""Sintesi e pausa non chiudono con una domanda dietro `hold_no_question` (F3).

La chiave e' spenta per default: con la config vuota il testo resta identico.
Accesa, solo i turni di trattenuta (`summary`/`pause`) perdono l'ultima frase
se interrogativa; mai l'unica frase, mai un punto interrogativo a meta' testo.
"""
import json

import pytest

from backend import experimental_directives
from backend.chat_logic import strip_closing_question
from backend.tests.test_smoke import (
    _FakeAIService,
    _TestSession,
    _ensure_guided_steps,
    _fake_user_identity,
    auth,
    client,
    main,
    models,
)


def test_the_switch_adds_no_prompt_text():
    configs = {experimental_directives.CONFIG_KEY: "hold_no_question"}
    keys = experimental_directives.enabled(configs)
    assert keys == ["hold_no_question"]
    assert experimental_directives.apply("BASE", keys) == "BASE"


def test_the_switch_is_off_by_default():
    assert experimental_directives.enabled({}) == []
    assert experimental_directives.is_enabled({}, "hold_no_question") is False


def test_last_interrogative_sentence_is_removed():
    text = "Hai letto i fattori con attenzione. Ti torna?"
    assert strip_closing_question(text) == "Hai letto i fattori con attenzione."


def test_the_only_sentence_stays_even_if_interrogative():
    assert strip_closing_question("Ti torna?") == "Ti torna?"


def test_a_statement_is_untouched():
    text = "Hai letto i fattori con attenzione. Va bene cosi."
    assert strip_closing_question(text) == text


def test_a_question_on_its_own_paragraph_is_removed():
    text = "Hai letto i fattori con attenzione.\n\nTi torna?"
    assert strip_closing_question(text) == "Hai letto i fattori con attenzione."


def test_a_soft_wrap_does_not_cut_the_sentence():
    text = "Hai letto i fattori\ncon attenzione. Ti torna?"
    assert strip_closing_question(text) == "Hai letto i fattori\ncon attenzione."


def test_a_question_inside_a_quote_mid_text_is_untouched():
    text = 'Ha detto "come stai?" e poi e uscito dalla stanza.'
    assert strip_closing_question(text) == text


def test_an_inverted_spanish_question_mid_text_is_untouched():
    text = "Ha chiesto \u00bfc\u00f3mo est\u00e1s? e ha continuato a parlare."
    assert strip_closing_question(text) == text


def test_a_final_question_in_quotes_is_removed_with_the_quote():
    text = 'Hai letto i fattori. Poi mi ha chiesto "come stai?"'
    assert strip_closing_question(text) == "Hai letto i fattori."


class _HoldAIService(_FakeAIService):
    def __init__(self, db=None, username=None):
        super().__init__(db, username)
        self.config["experimental_directives"] = "hold_no_question"


RAW = "Ecco cio che e emerso: hai letto i fattori con attenzione. Ti torna?"


def _post(monkeypatch, service_cls, raw, stream, sid):
    def output(*args, **kwargs):
        for char in raw:
            yield {"type": "content", "text": char}

    import backend.routes.chat as chat_routes
    monkeypatch.setattr(chat_routes, "AIService", service_cls)
    monkeypatch.setattr(service_cls, "stream_response", output)
    monkeypatch.setattr(service_cls, "get_response", lambda *args, **kwargs: raw)
    main.app.dependency_overrides[auth.get_identity_view_as] = _fake_user_identity
    response = client.post('/chat/stream' if stream else '/chat', json={
        'session_id': sid, 'message': 'Solo un riassunto', 'mode': 'factor-qa',
        'phase': 'sl-synthesis', 'questionnaire_type': 'QSA', 'language': 'it',
    })
    assert response.status_code == 200
    if stream:
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]
        return next(event for event in events if event.get('done'))
    return response.json()


def _cleanup(sid):
    main.app.dependency_overrides.pop(auth.get_identity_view_as, None)
    with _TestSession() as db:
        db.query(models.Log).filter_by(session_id=sid).delete()
        db.commit()


@pytest.mark.parametrize('stream', [False, True])
def test_on_summary_drops_the_closing_question(monkeypatch, stream):
    _ensure_guided_steps("QSA")
    sid = 'hold-on-stream' if stream else 'hold-on-sync'
    try:
        body = _post(monkeypatch, _HoldAIService, RAW, stream, sid)
        assert body['response'] == "Ecco cio che e emerso: hai letto i fattori con attenzione."
    finally:
        _cleanup(sid)


@pytest.mark.parametrize('stream', [False, True])
def test_off_summary_keeps_the_text_identical(monkeypatch, stream):
    _ensure_guided_steps("QSA")
    sid = 'hold-off-stream' if stream else 'hold-off-sync'
    try:
        body = _post(monkeypatch, _FakeAIService, RAW, stream, sid)
        assert body['response'] == RAW
    finally:
        _cleanup(sid)
