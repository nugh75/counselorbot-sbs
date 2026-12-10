# Handoff — #1182 isolamento test_stage_layout

## Stato
Completato: fix di isolamento applicato e verificato, PR da aprire.

## Fatto
- Riprodotto il fallimento: `pytest test_smoke.py test_stage_layout.py` →
  `test_guided_ui_texts_marks_free_steps_and_reads_the_flag` (`assert False is True`).
- Causa: `test_smoke` (importato prima nel modulo e da altre suite) sostituisce a
  livello di modulo `chat_routes.AIService` con un fake legato al proprio DB e privo
  della chiave `stage_choice_ui`; il patch trapela nei test successivi.
- Fix di solo isolamento in `backend/tests/test_stage_layout.py`: fixture autouse che
  ripristina la `AIService` reale sul DB isolato (stesso rimedio già usato in
  `test_no_follow_up.py`). Nessun cambiamento di prodotto.

## Verifiche
- `test_smoke.py + test_stage_layout.py` (URL CI): 221 passed.
- `test_stage_layout.py` da solo: 10 passed.
- Suite completa `backend/tests` con ratchet (URL CI, OLLAMA_* non impostate):
  6895 passed, 23 skipped, 6 failed. I 6 fallimenti sono solo dipendenze di sistema
  assenti in locale (graphviz `dot`: 4 test diagrammi; Tesseract OCR: 2 test
  `test_rag_pdf_upload`), installate dalla CI in `.github/workflows/backend-db.yml`.
  Nessun fallimento legato al codice; `test_stage_layout` verde anche in suite.
- `make guidance-check`: ok.

## Prossimi passi
- Commit, push del branch, PR non in bozza verso main, aggiunta al project board.

## Blocchi e rischi
- Nessun blocco di codice. Riprodurre la suite completa verde richiede graphviz e
  tesseract (apt) come in CI: non installabili senza sudo in locale.
