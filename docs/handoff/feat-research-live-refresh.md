# Handoff — feat/research-live-refresh (#1193)

## Stato
Implementazione completa sul branch `feat/research-live-refresh` (da `origin/main`); PR non in bozza da aprire.

## Fatto
- `frontend/src/lib/use-live-refresh.ts`: hook riusabile + motore `createLiveRefresh` senza React/DOM.
  - primo caricamento non silenzioso; refresh in sottofondo silenziosi.
  - ogni 60 s solo con `document.visibilityState === 'visible'`; disarmo a scheda nascosta.
  - refresh immediato al ritorno sulla scheda.
  - errore di rete: dati vecchi conservati, nessuna pagina di errore, timer continua.
  - restituisce `lastUpdated` (ultimo successo).
- Integrato in `ricerca/modifiche`, `ricerca/classifica`, `ricerca/chat`: fetch con flag `silent` che ritorna esito; niente spinner nei refresh; filtri/scroll/pannelli restano.
- Indicatore discreto «aggiornato alle HH:MM» (`live.updated` IT/EN in `i18n-research.ts`); in Modifiche anche il blocco in corso (`data.running_block`, solo header).
- `docs-counselorbot/funzionalita-counselorbot.md` e `CONTEXT.md` aggiornati.

## Verifiche
- `node --test --experimental-strip-types src/lib/use-live-refresh.test.ts` → 6/6 verdi.
- `npx eslint` sui file toccati → 0 errori.
- `npx tsc --noEmit` → nessun errore nei file toccati (restano errori preesistenti `guide-images.ts` / `guide-extra-images.ts` per PNG in `public/guide/` assenti nel worktree).
- `make guidance-check` → dopo l'aggiornamento docs.

## Prossimi passi
- Commit atomici, push, `gh pr create` verso `main` con milestone «Tappe a scelta e niente rilancio», `Closes #1193`, poi `gh project item-add 5`.
- Nessun merge.

## Blocchi e rischi
- PR #1189 (`fix/round-history-all-rounds`) tocca `modifiche/page.tsx` (`RoundHistoryPanel`): qui toccati solo fetch e intestazione. Se entra prima, merge di `origin/main` (no rebase).
