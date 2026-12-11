# Handoff — feat/single-end-estimate (#1212, fetta 5 riordino test)

## Stato
PR aperta verso main, non unita: la rivede il Timoniere.

## Fatto
- `scripts/experiment_rows.py`: una sola stima di fine. `fine_prevista` {da, a} per la coda (in cima a
  modifiche.json) e per ogni modifica con blocchi in attesa; `dati_del` (ultimo blocco finito),
  `prossimo_aggiornamento` (fine attesa del ciclo in corso, null a runner fermo).
- Calcolo: q1..q3 degli ultimi 40 cicli (inizio→inizio nel log, dopo-lavoro e pause compresi) × blocchi
  davanti + resto del ciclo in corso (quartili − minuti spesi; oltre q3: entro un altro IQR).
  Meno di 5 cicli o niente in attesa → null. Tolta `avanzamento.*.fine_stimata`.
- Corretto anche l'appaiamento degli intervalli: con meno di 39 inizi nel log davano tutti 0.
- Backend `/research/experiments`: `end`, `data_from`, `next_update`.
- Sito: home Ricerca e Modifiche mostrano la stessa frase (`EndEstimateLine`), niente calcolo proprio;
  testo a mano `scheda.decisione.testo` nascosto mentre la misura è in corso.
- Docs: conversation-simulation.md, funzionalita-counselorbot.md.
- Non toccati: `verdetto`, `fase`, `risultato_provvisorio`, formato di queue.json.

## Verifiche
- `python3 scripts/experiment_rows.py --self-test` ok (blocco oltre mediana, coda vuota, pochi cicli,
  dopo-lavoro, runner fermo con coda).
- pytest backend/tests/test_research_library.py: 36 passed (nessun DB usato).
- node --test research-experiments.test.ts: 10 pass; tsc pulito sui file toccati (solo errori .png
  preesistenti da next-env.d.ts mancante nel worktree); eslint ok; i18n:check ok; guidance-check ok.
- Prova in sola lettura sui dati reali: fine 13:17–14:56 con 25 blocchi, runner fermo.

## Prossimi passi
- Dopo il merge: installare experiment_rows.py nel worktree dati (lo fa il Timoniere).

## Blocchi e rischi
- L'intervallo si allarga con molti blocchi (somma dei quartili): voluto, prudente.
- Un ciclo mai chiuso nel log (niente da committare) smette di contare dopo 3 × q3.
