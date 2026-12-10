# Handoff — fix Ricerca → Modifiche con il giro v4 (#1185)

## Stato
Lavoro completo: crash riprodotto con test sui criteri reali del giro v4 e corretto nel frontend.

## Fatto
- Cause: i criteri `quota_max` del giro v4 arrivano a `experiments.crit.quota_max`, chiave assente in
  `frontend/src/lib/i18n-research.ts`; `researchText` (riga 570) faceva `texts[key][0]` su `undefined`,
  facendo scattare l'error boundary della pagina.
- Fix: `quota_max` aggiunto a `CriterionType` e campo opzionale `controllo` in `Criterion`;
  nuova etichetta IT/EN con la verifica e la soglia; `criterionLabel` (page) e `criterionText`
  (ChangeVerdict) passano `check` dal dato reale.
- Test di regressione: `frontend/src/lib/research-experiments-v4-criteria.test.ts` con i criteri
  reali di `/research/experiments` (incluso `quota_max` e i quattro `controllo`).

## Verifiche
- Riproduzione pre-fix: `TypeError: Cannot read properties of undefined (reading '0')` in
  `researchText` da `experiments.crit.quota_max`.
- Post-fix: `npm test` in `frontend` → 1061 test passati; test di regressione verde.
- `npm run lint` → 0 errori (55 warning preesistenti).
- `npx tsc --noEmit` → solo errori preesistenti su `public/guide/**/*.png` mancanti; nessun errore
  nei file toccati.
- `make guidance-check` → documentazione allineata.

## Prossimi passi
- PR non in bozza verso `main`, milestone «Tappe a scelta e niente rilancio», aggiunta al Project 5.
- Merge dal proprietario; nessun deploy manuale richiesto.

## Blocchi e rischi
- Nessun blocco. Il backend `research_library.py` serve già `quota_max` senza modifiche.
