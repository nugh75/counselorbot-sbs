# Handoff — feat/classe-strumenti (S9, #1088)

## Stato
Implementazione completa; PR non in bozza verso main da aprire. Nessun merge.

## Fatto
- `frontend/src/lib/class-tools.ts`: filtro puro `enabledClassToolKeys` (esclude
  strumenti disattivati, bloccati, forum e sempre attivi) e `classToolHref`
  (strumenti avviati nella vista di classe, pagina dedicata per personali/supporto).
- `frontend/src/components/profile/ClassToolsSection.tsx`: sezione «Strumenti»
  con le scorciatoie, riusa `InstrumentCatalog`/`resolveActiveStudentTools`,
  `EntryLink` e `ToolIllustration`.
- Area studente (`PersonalAreaHome`): la sezione compare quando è attiva una vista
  di classe (`restricted` e non «Tutti gli strumenti»).
- Panoramica docente (`/docente/classi/[id]`): la stessa sezione in anteprima,
  calcolata dalle impostazioni della classe.
- Testi in sei lingue in `i18n-class-tools.ts`; guida aggiornata in
  `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `node --test` nuovo filtro + class-settings: 10/10.
- `npm run test:ci`: 1015 passati, 0 falliti.
- `npx next typegen && npx tsc --noEmit -p .`: 0 errori.
- ESLint intero frontend: 0 errori (55 warning preesistenti).
- `npm run build`: completata.
- `npm run i18n:check`: 4024 chiavi in 6 lingue.
- `make guidance-check`: allineata.

## Prossimi passi
- Aprire PR non in bozza, aggiungerla al Project 5, non mergiare.
- Il corpo PR riporta l’elenco risultante con le impostazioni di default.

## Blocchi e rischi
- Nessuna migrazione né modifica backend/DB.
- Con più classi e vista «Le mie classi» la sezione mostra l’unione consentita,
  come gli altri controlli di accesso.
