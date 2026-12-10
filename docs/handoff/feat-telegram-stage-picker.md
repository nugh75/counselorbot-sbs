# Handoff feat/telegram-stage-picker — F7 tappe a scelta su Telegram (#1165)

## Stato
Implementazione F7 completa, dietro interruttore `stage_choice_ui` spento di default.
Test verdi; docs aggiornate. Pronta per commit/PR.

## Fatto
- `backend/telegram_state.py`: `_stage_choice_enabled` legge la config
  `stage_choice_ui`; `_stage_options`/`_keyboard_for` costruiscono la tastiera con
  le sole tappe mancanti (da `stage_layout.stage_progress`) + Sintesi + Concludi
  quando la tappa corrente è libera; `_step_keyboard(language, options)` esteso.
- Callback `step:go:<id>` validato: solo tappe libere e sintesi dello strumento
  corrente, altrimenti rifiuto con messaggio e tastiera corrente.
- `_advance_step` su tappa libera apre il selettore invece di saltare alla
  successiva; `flow:resume` ripropone le tappe mancanti. Percorsi lineari e
  interruttore spento: tastiera e comportamento identici a oggi.
- Testi bot it/en (`btn_synthesis`, `stage_pick`, `stage_invalid`).
- Guida funzionalità e `CONTEXT.md` aggiornati.

## Verifiche
- `pytest backend/tests/test_telegram_stage_choice.py` → 11 passed (Postgres usa e getta).
- `pytest test_class_access_telegram.py test_institute_credentials_telegram.py test_stage_layout.py` → 28 passed.
- `make guidance-check` ok.

## Prossimi passi
1. Commit atomici + PR non in bozza, milestone «Tappe a scelta e niente rilancio».

## Blocchi e rischi
- Interruttore spento: comportamento identico a oggi (nessun percorso toccato).
- La sintesi è offerta anche con tappe mancanti (D3a); nessuna conferma nel bot.
- Con `stage_choice_ui` acceso il server deve avere la config impostata dall'admin.

## Bug non registrati
Nessuno.
