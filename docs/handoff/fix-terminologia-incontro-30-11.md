# Handoff — Terminologia pedagogica (incontro 30/11)

Branch: `fix/terminologia-incontro-30-11`. Milestone: «Incontro 30/11 · Terminologia pedagogica» (#1078–#1083).

## Stato
In corso. PR da aprire verso `main`, non mergiare. Nessuna modifica a dati, API o schema: solo stringhe.

## Fatto
- #1078 taccuino studente → «Il mio taccuino (studente)» (6 lingue, `i18n-personal-area.ts`).
- #1079 taccuino docente → «Profilo del docente orientatore» (label + breadcrumb, `i18n-teacher-area.ts`).
- #1081 «Pensare il futuro» → «Pensare al futuro» in UI, guida e testi visibili (frontend, docs-counselorbot, Bussola).
- #1082 «Tre futuri possibili» → «Tre possibili visioni» (schermata scenari + descrizioni, 6 lingue).
- Guida aggiornata: `docs-counselorbot/funzionalita-counselorbot.md` (necessaria a `make guidance-check`), guide docente/studente, CONTEXT/HANDOFF.

## Verifiche
- `node scripts/check-i18n.mjs` PASS (4024 chiavi, 6 lingue).
- `npm run build` PASS.
- Test unitari `teacher-area.test.ts` e `personal-area.test.ts` PASS.
- `tsc --noEmit` standalone fallisce su `next-env.d.ts` assente (immagini guida): pre-esistente, risolto dal build.

## Aperti / da decidere
- #1080 «Profilo studente di prova»: la issue non indica il punto esatto; chiarire col Timoniere se rinominare la voce/elenco «Taccuini di prova», la pagina del singolo profilo o il badge «Studente di prova».
- #1083 dimensione esplorativa: richiede revisione dei testi con il docente; applicata solo la parte chiara (#1082 «visioni» + copy già ipotetico). Resta `Refs #1083`.

## Prossimi passi
1. Risposta Timoniere su #1080/#1083 → applicare i ritocchi di copy.
2. Eseguire `make guidance-check`, poi PR non in bozza + `gh project item-add 5`.
3. Aggiornare il task nel Diario e `worker_done`.
