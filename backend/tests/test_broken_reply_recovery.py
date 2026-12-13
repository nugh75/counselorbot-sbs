"""Risposte rotte: ripresa senza ragionamento, testo tagliato, alfabeto estraneo.

Cause misurate sulle chat simulate (dicembre 2026): il ragionamento che consuma lo spazio
della risposta (nessun testo o testo tagliato) e caratteri CJK in mezzo all'italiano.
"""
import os
from types import SimpleNamespace as NS

os.environ.setdefault("COUNSELOR_TRANSLATE_DISABLED", "1")
os.environ.setdefault("ADMIN_SYNC_DISABLED", "1")

from backend.ai_service import AIError, AIService, failure_kind, foreign_script  # noqa: E402


def make_ai(local_call, local_stream=None, reserve_text="Risposta della riserva."):
    """AIService minimo: un modello locale con ragionamento e una riserva."""
    ai = AIService.__new__(AIService)
    ai.config = {}
    ai.personal_target = ai.personal_error = ai.chatgpt_model = None
    ai.personal_reasoning = ai._reasoning_effort_override = ai._preset_reasoning_effort = None
    ai._disable_thinking = False
    ai.last_usage = ai.last_thinking = ai.last_completion = None
    ai.calls = []

    def reserve(*args, **kwargs):
        ai.calls.append(("reserve", None))
        return reserve_text

    ai._providers = {
        "ollama": {"call": local_call(ai), "stream": local_stream(ai) if local_stream else None},
        "reserve": {"call": reserve, "stream": None},
    }
    ai._targets = lambda provider, model: [("ollama", "qwen"), ("reserve", "gemma")]

    def attempt_input(provider, model, message, system, history, max_tokens, streaming):
        ai.last_completion = ai.last_thinking = ai.last_usage = None
        ai._reasoning_plan = NS(enabled=not ai.disable_thinking, max_tokens=100)
        return ai._providers[provider], 100, message, system, history, NS(restore=lambda t: t, stream_restorer=lambda: None)

    ai._attempt_input = attempt_input
    ai._attempt_report = lambda attempt: None
    return ai


def thinking_only_then_answer(ai):
    def call(message, system, model, **kwargs):
        thinking = not ai.disable_thinking
        ai.calls.append(("ollama", thinking))
        if thinking:
            ai._record_completion(None, False, True)
            return ""
        return "Risposta completa."
    return call


def test_reasoning_only_is_retried_on_the_same_model_without_reasoning():
    ai = make_ai(thinking_only_then_answer)
    assert ai.get_response("Ciao", "sistema", "chat") == "Risposta completa."
    assert ai.calls == [("ollama", True), ("ollama", False)]
    assert [a.get("recovery") for a in ai.last_attempts] == [None, "no_reasoning"]
    assert ai._reasoning_effort_override is None  # la ripresa vale solo per quel tentativo


def test_reply_cut_by_the_output_limit_is_not_shown_and_is_retried():
    def call_factory(ai):
        def call(message, system, model, **kwargs):
            thinking = not ai.disable_thinking
            ai.calls.append(("ollama", thinking))
            if thinking:
                ai._record_completion("length", True, True)
                return "La frase si interrompe a"
            ai._record_completion("stop", True, False)
            return "La frase arriva in fondo."
        return call
    ai = make_ai(call_factory)
    assert ai.get_response("Ciao", "sistema", "chat") == "La frase arriva in fondo."
    assert ai.last_attempts[0]["error_kind"] == "output_limit"


def test_foreign_script_is_retried_once_then_the_reserve_answers():
    def call_factory(ai):
        def call(message, system, model, **kwargs):
            ai.calls.append(("ollama", not ai.disable_thinking))
            return "Ora il passo su come解释了 spieghi."
        return call
    ai = make_ai(call_factory)
    assert ai.get_response("Ciao", "sistema", "chat") == "Risposta della riserva."
    assert [a.get("error_kind") for a in ai.last_attempts[:2]] == ["garbled", "garbled"]
    assert [a.get("recovery") for a in ai.last_attempts] == [None, "again", None]


def test_no_retry_when_reasoning_was_already_off():
    def call_factory(ai):
        def call(message, system, model, **kwargs):
            ai.calls.append(("ollama", not ai.disable_thinking))
            ai._record_completion(None, False, False)
            return ""
        return call
    ai = make_ai(call_factory)
    ai._disable_thinking = True
    assert ai.get_response("Ciao", "sistema", "chat") == "Risposta della riserva."
    assert ai.calls == [("ollama", False), ("reserve", None)]


def test_stream_that_only_thinks_is_retried_without_reasoning():
    def stream_factory(ai):
        def stream(message, system, model, **kwargs):
            if not ai.disable_thinking:
                yield {"type": "reasoning", "text": "penso e basta"}
                return
            yield {"type": "content", "text": "Risposta in streaming."}
        return stream
    ai = make_ai(thinking_only_then_answer, stream_factory)
    items = list(ai.stream_response("Ciao", "sistema", "chat"))
    assert [i["text"] for i in items if i["type"] == "content"] == ["Risposta in streaming."]
    assert [a.get("recovery") for a in ai.last_attempts] == [None, "no_reasoning"]
    assert ai._reasoning_effort_override is None


def test_foreign_script_needs_cjk_absent_from_the_chat():
    assert foreign_script("su come解释了", "Ciao")
    assert not foreign_script("你好", "Scrivi 你好")
    assert not foreign_script("Testo italiano.", "Ciao")
    assert failure_kind(AIError("Il modello ha mescolato un alfabeto diverso nella risposta")) == "garbled"
