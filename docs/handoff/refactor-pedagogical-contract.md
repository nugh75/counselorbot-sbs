# Handoff — refactor/pedagogical-contract (s14)

## Stato
Implementazione completa, PR https://github.com/nugh75/counselorbot-sbs/pull/1131 aperta verso main. **Merge solo dopo l'ok dell'utente sulla pagina di revisione** `docs/prompts/contratto-pedagogico.md`.

## Fatto
- `backend/prompt_contract.py`: contratto unico, regole come coppie (piena, compatta), `step_kind` (intro / exploration / advice dal registro), spiega+controlla in esplorazione, consigli solo nel passo dedicato.
- Forme compatte di FACILITATION, SELF-QUESTIONING, GUIDED CHOICE, QUESTIONNAIRE DESCRIPTION, SESSION NOTES, VISIBLE RESPONSE FORMAT; `[THINKING]` compatto come variante ristretto seminata.
- `chat_preparation.py`: per i livelli `short_prompt` scambia i blocchi pieni con i compatti nel resto dell'envelope.
- Registro: campo `explanations`; `prompt_health` segnala testi personalizzati con «spiega solo se richiesto».
- Testi di fabbrica: intro/patti «spiego man mano e controllo», tolti `[SYNTHESIS ADVICE]` e doppioni (qpcc, essenziale, secondo livello, intro rules).
- Migrazione una tantum all'avvio: aggiorna solo righe identiche al vecchio testo di fabbrica.
- Guida `docs-counselorbot/funzionalita-counselorbot.md` aggiornata.

## Verifiche
- Canale locale: contratti 735-960 token (byte/4) per tipo di passo; sl-synthesis tiene 4 turni di storico (prima 0).
- Suite backend completa su Postgres di test: 6544 passati; le failure (concorrenza, migrazioni, istituti, OCR, forum_privacy, smoke IDEA, batteria su API live) si riproducono identiche sul codice di main nello stesso ambiente. Le 3 del ratchet `test_dual_db_checks` dipendono solo da `PYTHONPATH` (passano con la radice del repo).
- `make guidance-check`: allineata.

## Prossimi passi
- Utente: rivedere e approvare la pagina di revisione. Deciso il 2026-12-04: le 11 righe DB personalizzate si riallineano una volta (`APPROVED_OVERWRITE`, storico conservato); nel turno che spiega un concetto la scelta della GUIDED CHOICE arriva al turno dopo.
- Dopo il merge: rebuild/deploy normale; la migrazione gira all'avvio (nessun passo sudo).

## Blocchi e rischi
- Le forme compatte sono più brevi: verificare in produzione sul modello locale che spieghi+controlli senza perdere il formato dei blocchi privati.
- Snapshot del canale grande: ogni modifica voluta ai prompt richiede `UPDATE_CONTRACT_SNAPSHOTS=1`.
