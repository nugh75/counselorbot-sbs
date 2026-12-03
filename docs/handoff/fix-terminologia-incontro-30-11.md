# Handoff — Terminologia pedagogica (incontro 30/11)

Branch: `fix/terminologia-incontro-30-11`. Milestone: «Incontro 30/11 · Terminologia pedagogica» (#1078–#1083).

## Stato
Lavoro completo, PR da aprire verso `main`, non in bozza, non da mergiare. Solo stringhe: nessuna modifica a dati, API, schema, rotte o identificatori di codice.

## Fatto
- #1078 taccuino studente → «Il mio taccuino (studente)» in nav, pagina, intro e guida (6 lingue).
- #1079 taccuino docente → «Profilo del docente orientatore» (voce, breadcrumb, form, errori, tooltip, guida).
- #1080 (opzione C owner) taccuino/studente di prova → «Profilo studente di prova» / «Profili studenti di prova» in UI, form, elenco, badge, guida e testi indicizzati (6 lingue).
- #1081 «Pensare il futuro» → «Pensare al futuro» in UI, guida, Bussola e testi visibili.
- #1082 «Tre futuri possibili» → «Tre possibili visioni» (schermata scenari + descrizioni, 6 lingue).
- #1083: solo parte chiara (#1082 + copy già ipotetico); resta `Refs #1083`, e-mail invito classe fuori scope (S3).

## Verifiche
- `node scripts/check-i18n.mjs` PASS (4024 chiavi, 6 lingue).
- `npm test` PASS (940 test).
- `npm run build` PASS; ESLint sui file toccati PASS.
- `make guidance-check` PASS (docs-counselorbot aggiornato).
- `tsc --noEmit` da solo richiede `next-env.d.ts` generato dal build; con il build non ci sono errori.

## Prossimi passi
1. Push del branch e `gh pr create` non in bozza verso `main`; corpo con `Closes #1078 #1079 #1080 #1081 #1082` e `Refs #1083`.
2. `gh project item-add 5 --owner nugh75 --url <pr-url>`.
3. Aggiornare il task del Diario e inviare `worker_done`.

## Rischi
- I prompt dei counselor nel DB non sono toccati: eventuali testi runtime restano invariati finché l'owner non allinea la fabbrica.
