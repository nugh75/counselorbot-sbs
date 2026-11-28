# Handoff — rimozione del vecchio Consiglio orientativo (#1053)

Stato: lavoro completo sul branch `chore/remove-orientation-recommendation-1053`,
da `origin/main` con «Pensare il futuro» 1/3 e 2/3. PR aperta, non mergiata.

## Fatto

- Backend: rimossi rotta, modulo di bozza, modello e generatore PDF del vecchio
  documento; migrazione idempotente `20261129_drop_orientation_recommendations`
  registrata in `backend/main.py` esegue `DROP TABLE IF EXISTS`.
- Frontend: rimossi scheda, componente, parser, testi in sei lingue e test; il
  tab classe resta con «Pensare il futuro».
- Guida docente: la voce «guidance» diventa «futuro» e descrive la lettura
  «Come pensa il futuro» e le note append-only.
- Documentazione aggiornata: `CONTEXT.md`, `funzionalita-counselorbot.md`,
  `piano-interventi.md`, guide docenti/studenti, `pensare-il-futuro.md`,
  `whole-journey-noticing.md`. Eliminato `orientation-recommendation.md`.
- Il test di isolamento forum include ora `backend.routes.futuro` (era rosso
  anche su `origin/main` dopo #1064).

## Fuori scope, intatto

`orientation_sessions`, `orientation_referrals`, `orientation_events`,
`institution_orientation_categories`, `orientation_tool_briefs`,
`recommendation_history` e le parti di `backend/orientation.py` usate da
directory, eventi, referral e brief. La Bussola conserva le sue API e il suo
id `bussola-recommendations` (solo rinominato il tipo/i l'id per il grep).

## Verifiche

- Postgres 16 effimero (`s17-pg`, rimosso): migrazione drop due volte, prompt
  registry/health/factory, class council, noticing, orientation directory e
  referral, forum privacy, test data exclusion.
- Frontend: `npm ci`, `npm test` (932), `npm run i18n:check`, `npx tsc --noEmit`
  dopo `next typegen`, ESLint sui file toccati (solo warning preesistenti).
- `python3 scripts/check-platform-guidance.py --base origin/main` verde.
- `grep` di accettazione: restano solo storia, audit, handoff, prompt storico e
  la migrazione di drop.

## Dopo il merge

Nessun passo manuale: il drop è idempotente all'avvio del backend. Se si vuole
anticiparlo, riavviare i container con `docker compose up -d --build`.
