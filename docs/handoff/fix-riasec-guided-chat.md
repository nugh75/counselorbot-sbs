# Handoff — fix/riasec-guided-chat (s12-riasec-guided)

## Stato
Correzione completa, test verdi; PR verso main (non mergiata). Bug Diario ba5fe8b8.

## Causa
RIASEC (PR #1056) era uscito di proposito senza chat guidata: 0 passi in
`guided_steps`, nessun «Avvia la chat» nella pagina risultati, e `/?start=RIASEC`
rimandava sempre al questionario, quindi una compilazione salvata non si poteva
riprendere. Riprodotto su Postgres di test: `/qsa/guided-ui-texts` → ZTPI 8 passi, RIASEC 0.

## Fatto
- Backend: `DEFAULT_RIASEC_GUIDED_STEPS` (5 passi, `label_i18n` en/es/fr/de/sv),
  modalità `riasec-factor` → `prompt_riasec_factor` (totali 0-40, mai il codice a tre
  lettere), seed pigro in `_ensure_questionnaire_guided_steps` (solo righe mancanti),
  registrazioni in prompt_registry/factory_alignment/updates/revisions, `riasec-intro`
  tra i passi di benvenuto, `riasec-profilo` passo descrittivo.
- Frontend: «Avvia la chat» nel risultato RIASEC; profilo locale con totali grezzi;
  formatter chat `/40`; `/?start=RIASEC` va al questionario solo senza compilazioni
  salvate, altrimenti scelta metodo («Riprendi» + «Compila il questionario», niente
  inserimento manuale); Compilazioni sincronizza anche RIASEC.
- Docs: `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `backend/tests/test_riasec_guided.py` (nuovo) + registry/health/futuro/riasec su Postgres.
- `frontend/src/lib/riasec-guided-chat.test.ts`, `questionnaire-sources.test.ts`; `npm test`, build, `make guidance-check`.

## Prossimi passi
- Deploy: rebuild backend+frontend. I passi RIASEC si creano alla prima apertura
  della chat (nessun riavvio speciale, nessun sudo).
- Domande suggerite per passo (`guided_step_questions_seed`) e meta prompt RIASEC: non fatti.

## Blocchi e rischi
- `questionnaireSource('RIASEC')` ora dà il link in app: compare anche in /filo (s11).
