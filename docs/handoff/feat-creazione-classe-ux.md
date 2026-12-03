# Handoff — feat/creazione-classe-ux (S13, #1084)

## Stato
Implementate le proposte 1-7 dell'audit `docs/audits/2026-12-03-creazione-classe.md`.
Verifiche locali eseguite. PR aperta: https://github.com/nugh75/counselorbot-sbs/pull/1112

## Fatto
- Errori di creazione mappati per 400/403/409/422/5xx/network, `role="alert"`,
  focus sul campo coinvolto (nome o istituto), form conservato.
- Etichette visibili «Scuola/ente (testo libero)» e «Istituto registrato
  (opzionale)» in 6 lingue; spiegazione + link Istituti se lista vuota o in errore.
- Banner «Classe creata» nell'hub (`?created=1`) con codice, link e «Invita studenti».
- Creazione indipendente dal caricamento di `GET /admin/groups`.
- Avviso non bloccante per nome classe già usato dal docente.
- Link invito: loading/errore/riprova; fallback `origin + /gruppo?g=CODICE`;
  corpo e-mail mai con link vuoto.
- Fascia «Primaria»: `AUDIENCE_BANDS` in `backend/reading_audience.py`, validazione
  gruppi/piani, select frontend, i18n. Decisione owner: fascia più protettiva,
  nessuna voce esistente marcata primaria.

## Verifiche
- `backend/tests/test_certified_readings.py` 28/28 (Postgres `counselorbot_test`).
- `npm test` frontend 962 pass; i18n check; `tsc --noEmit`; ESLint 0 errori;
  `npm run build`; guidance check e unit test.

## Prossimi passi
- Commit atomici, push, PR non in bozza con `Closes #1084`, aggiunta al Project 5.
- Segnalare nel corpo PR i due bug S10 risolti (errore generico, link vuoto).
- Passo manuale: con la fascia primaria non si vede alcuna lettura finché
  qualcuno non marca le voci adatte.

## Blocchi e rischi
- Nessun blocco. Verifica browser manuale non eseguita (vietato dev env/browser).
