# Handoff — «Pensare il futuro» interfaccia (compito 2/3)

Stato: UI completa per chat studente, lettura condivisa e scheda docente.
Pronta per la revisione; la rimozione del vecchio Consiglio orientativo è il
compito 3/3 (#1053).

## Cosa è stato fatto

- Chat FUTURO: card selezionabili al passo `futuro-riconosco` con `aria-pressed`
  e invio come messaggio dello studente; il `kind` non compare mai.
- Scenari al passo `futuro-scenari`: «Scelgo questo» invia subito, «Modifica»
  apre un campo precompilato modificabile prima dell'invio.
- `goal_draft` al passo `futuro-passo` usa `GoalDraftCard` esistente; il POST
  `/user/goals` avviene solo su «Salva come obiettivo».
- `FUTURO` è ora in `GOAL_INSTRUMENTS` (frontend): niente fasi finali generiche
  e la proposta obiettivo vive nell'ultimo passo.
- `FuturoNoticePanel` condiviso: sezioni, citazioni verificate, spunti, note
  con autore/ruolo/data, aggiunta nota, stati empty/missing/stale/ready e
  generazione per chunk come il Noticing.
- Studente: pannello nella pagina Compilazioni quando è selezionata una
  sessione FUTURO. Docente: scheda «Pensare il futuro» accanto a «Consiglio
  orientativo» nella pagina classe.
- i18n nelle sei lingue in `frontend/src/lib/i18n-futuro.ts`.

## File chiave

`frontend/src/lib/futuro-blocks.ts`, `futuro-notice.ts`, `i18n-futuro.ts`,
`components/qsa/FuturoCards.tsx`, `FuturoScenarios.tsx`,
`components/futuro/FuturoNoticePanel.tsx`, `components/teacher/ClassFuturoTab.tsx`.

## Per il compito 3/3 (#1053)

- Rimuovere la scheda `orientation` (Consiglio orientativo) e i suoi testi,
  lasciando intatta la nuova scheda `futuro`.
- Non cancellare dati o tabelle del vecchio Consiglio senza conferma esplicita.
- Verificare che i riferimenti al Consiglio spariscano da guide e prompt.

## Verifica

`cd frontend && npm test`, `npx tsc --noEmit`, ESLint sui file toccati,
`npm run i18n:check`; `python3 scripts/check-platform-guidance.py --base origin/main`.
