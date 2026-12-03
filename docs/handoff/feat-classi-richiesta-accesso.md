# Handoff — Richiesta accesso docente a una classe (#1086)

Branch: `feat/classi-richiesta-accesso` (da `origin/main`). PR separata.

## Stato
Implementazione completa; verifiche in corso prima del commit.

## Fatto
- Backend: tabella additiva `group_access_requests` (creata da `create_all`,
  nessuna migrazione distruttiva), stato pending/approved/rejected. Rotte:
  `GET/POST /teacher/group-access-requests` (codice o link classe),
  `GET /admin/groups/{id}/access-requests`,
  `POST .../{rid}/approve` e `.../reject` (solo titolare/admin).
  L'approvazione crea `GroupShare` co_teacher con lo stesso contratto degli
  inviti via email (#1072). Rifiuto non crea nulla. Riapertura dopo rifiuto.
- Frontend: form in Area docenti → Le mie classi (`GroupsPanel accessRequests`)
  con codice/link e lista esiti; richieste in attesa nella colonna docenti della
  classe (approva/rifiuta). Testi in `i18n-class-settings.ts` (6 lingue).

## Verifiche
- `backend/tests/test_group_access_requests.py` 4/4 su Postgres
  `counselorbot_test`; suite inviti/integrità 25/25.
- `npx tsc --noEmit`, `npm test` 942/942, `npm run i18n:check`, eslint, build.
- `python3 scripts/check-platform-guidance.py --base origin/main`.

## Prossimi passi
- Aprire PR non in bozza verso main, aggiungere al project 5, non mergiare.

## Blocchi e rischi
- La tabella nuova è solo additiva (drop reversibile). Nessun dato esistente
  modificato.
