# Handoff — Terminologia pedagogica (incontro 30/11)

Branch: `fix/terminologia-incontro-30-11`. PR #1103 verso `main`, non in bozza, non da mergiare. Milestone «Incontro 30/11 · Terminologia pedagogica» (#1078–#1083).

## Stato
PR mergiabile (GitHub: `MERGEABLE`, `UNSTABLE` per i check). Conflitto con `origin/main` risolto con merge (mai rebase/force).

## Fatto
- #1078 taccuino studente → «Il mio taccuino (studente)» (6 lingue).
- #1079 taccuino docente → «Profilo del docente orientatore» (voce, breadcrumb, form, errori, tooltip, guida).
- #1080 (opzione C owner) taccuino/studente di prova → «Profilo studente di prova» / «Profili studenti di prova» in UI, guida e testi indicizzati.
- #1081 «Pensare il futuro» → «Pensare al futuro»; #1082 «Tre possibili visioni».
- #1083 parziale, `Refs #1083` (testi con il docente; e-mail invito = S3).
- Merge di `origin/main` (`6ffa64bd`, #1100/#1101) con conflitto risolto in `docs-counselorbot/funzionalita-counselorbot.md` tenendo entrambe le parti.

## Verifiche
- `node scripts/check-i18n.mjs` PASS; `npm test` PASS (943); `npm run build` PASS; ESLint PASS; `make guidance-check` PASS.
- Test Postgres su branch e su `origin/main` (worktree temporaneo, DB `counselorbot_test` su Postgres 15 locale):
  - stessi 8 fallimenti su entrambi: `test_forum_privacy::test_forum_import_graph_has_no_ai_rag_context_or_export_path`, `test_platform_guidance::test_offline_catalog_includes_both_event_tools[it/en/es/fr/de/sv]`, `test_smoke::test_idea_step_directive_reaches_the_turn_that_carries_its_label`.
  - i 2 `test_institute_auth` passano localmente su entrambi; in CI risultano rossi, da considerare flaky/preesistenti. Coordinator conferma gli stessi 10 anche su #1104.
  - `test_platform_guidance`: `_tools_named_in(_PLATFORM_HELP[lang])` non riconosce `FUTURO` già su `origin/main` → preesistente, non corretto.

## Prossimi passi
- Revisione e merge della PR #1103 da parte del Timoniere.
- Allineamento eventuale dei prompt di fabbrica (i prompt DB non sono toccati).
