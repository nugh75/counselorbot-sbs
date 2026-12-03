# Handoff — fix/locale-null-crash (S14 hotfix)

## Stato
Completo: fix applicato e verificato, commit e PR in preparazione verso main (non mergiata).

## Fatto
- Reso null-safe `locale` sui dati server: `ClassPathHeroCard.tsx:231`,
  `ResultsDeepDiveFlow.tsx:192`, `AdministrationStepFlow.tsx:406`,
  `ClassPathsTab.tsx:915`, `AdministrationPlansPanel.tsx:520` e `:789`.
- Estratto helper puro `joinLabelParts` in `frontend/src/lib/path-activity.ts`:
  salta i valori mancanti e non lascia ` · ` vuoti.
- Tipi: `PathActivity.choices[].locale` e `AdministrationResult.locale` ora `string | null`
  (in DB `questionnaire_results.locale` è `nullable=True`).
- Test unitario `joinLabelParts` con locale null in `path-activity.test.ts`.
- Non toccati i `.locale.toUpperCase()` su costanti (`localeOptions`, `TEMPLATE_LOCALES`).

## Verifiche
- `npx next typegen && npx tsc --noEmit -p .`: ok (0 errori).
- `npm run i18n:check`: pass. `npx eslint` intero frontend: 0 errori, 55 warning.
- `npm test`: 966/966. `npm run build`: ok.
- Nessun dev env, browser o Docker avviati.

## Prossimi passi
- Revisione e merge della PR da parte del Timoniere; deploy frontend (nessun passo sudo).

## Blocchi e rischi
- Il dato null è legittimo e resta null nel DB: il fix è solo di visualizzazione.
