# Handoff — feat/readable-experiment-card (#1228)

## Stato
Implementazione completa, verifiche verdi, PR aperta verso main (non mergiata: la mergia il Timoniere).
Ricostruzione del sito test a carico del Timoniere (nessun Docker/dev env usato qui).

## Fatto
- `frontend/src/lib/research-experiments.ts`: funzioni pure `pairResult`, `changeHeadline`
  (esito unico: su quanti modelli funziona, che cosa peggiora dove, posizione sul semaforo),
  `modelLabels`, `nextStep` (niente testo scaduto a blocchi finiti), `directColumn`, `judgeScores`;
  `compactMeasure` ora dà «69→72» e le tre dimensioni del confronto («47·46·44»).
  Tolto `pairOutcome` (usato solo dal vecchio «Com'è andata»).
- `frontend/src/app/ricerca/modifiche/page.tsx`: scheda dello schema approvato (stato fase·decisione,
  Esito a parole, tabella, punteggio del giudice, legenda, Decisione + Confronta chat per modello,
  tre pannelli: Dettagli per modello / Cosa è stato cambiato / Un esempio). Una sola riga «Dati delle …».
- `components/research/ChangeVerdict.tsx`: `ModelDetails` (al posto di `VerdictPanel`), `CardStatus`,
  `ResultBadge`, `criterionShort`/`criterionLabel` (niente soglia vecchia nel metodo a tre esiti).
  «ricalcolato / verdetto originale» solo nei dettagli. Tolti `ChangeBadge`, `ChangeOutcome`.
- i18n-research: nuove chiavi IT/EN (le altre lingue leggono l'inglese), tolte le chiavi orfane.
- Guida `docs-counselorbot/funzionalita-counselorbot.md` aggiornata.

## Verifiche
- `npm test` (node --test, 1094 test) verde; nuovi test in `research-experiments-card.test.ts`.
- Esito controllato sui dati reali dell'API (file nello scratchpad, non nel repo):
  «Una domanda per tappa» → funziona su 2 modelli su 3, peggiora autonomia su qwen3.8 27B.
- `npm run lint` 0 errori; `npm run build` ok (il primo lancio esce con un avviso di sicurezza di
  Next.js 16.4.3 che consiglia l'upgrade; il secondo lancio passa).
- `make guidance-check` ok.

## Prossimi passi
- Timoniere: revisione PR, merge, rebuild del sito test, controllo visivo della scheda.

## Blocchi e rischi
- Avviso di sicurezza Next.js (upgrade consigliato): fuori compito, segnalato al Timoniere.
- La regola del «funziona» per modello è derivata (effetto cercato migliora e niente peggiora):
  se il Timoniere vuole un'altra definizione, cambia solo `pairResult`.
