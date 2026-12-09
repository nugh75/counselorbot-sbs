# Handoff — fix synthesis context 502 (#1179)

## Stato
Completo: fix implementato e testato. PR #1180 aperta e non in bozza.

## Fatto
- Riprodotto il bug: con tutti i modelli della catena in `output_limit`,
  `_response_with_fallback` avvolge l'errore in un `AIError` generico; `failure_kind`
  guardava solo il messaggio del wrapper, quindi `journey_context` non riconosceva
  `output_limit` e rispondeva 502 (`stage=synthesis_context`).
- `backend/ai_service.py`: `failure_kind` ora applica `_message_failure_kind` a ogni
  nodo della catena `__cause__`/`__context__`, così un `output_limit` avvolto resta
  `output_limit` e il ripiego (retry 1200 token → parte verbatim) scatta.
- `backend/tests/test_prompt_routing.py`: test che simula l'errore avvolto dal
  failover e verifica `journey_coverage=raw_fallback` + contenuto originale.
- Docs: `docs-counselorbot/funzionalita-counselorbot.md` e
  `docs/implementazione/prompt-audit-api.md` aggiornati.

## Verifiche
- `pytest test_prompt_routing.py test_factor_name_rendering.py` verdi.
- `pytest test_chat_preparation.py test_server_side_step_closure.py` verdi tranne
  `test_live_audit_fallback_receives_original_history`, già fallito su origin/main
  (PII/NER locale non disponibile, non correlato).
- `pytest test_self_questioning.py test_auxiliary_calls_59.py
  test_facilitation_contract.py test_guided_chat_headroom.py`: 816 passed.
- `make guidance-check` verde; `py_compile` ok.

## Prossimi passi
- Aprire PR non in bozza, milestone «Tappe a scelta e niente rilancio», aggiungere a
  project 5. Timoniere ricostruisce il backend di test dopo il merge.

## Blocchi e rischi
- Nessun blocco. Nessun cambio con contesto piccolo: il ripiego tocca solo il ramo
  `len(chunks) > 1` in riduzione con `output_limit`.
