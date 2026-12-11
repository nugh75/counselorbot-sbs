# Handoff — feat/research-home-today (Fetta 9a, #1220)

## Stato
Fatto, PR aperta verso main (non in bozza). Prima PR di tre: Modifiche a schede e Modelli snella NON sono qui.

## Fatto
- Home `/ricerca` → «Oggi» (schema docs/proposte/riordino-test.md §3): In corso (modifiche `fase`=in_misura,
  blocchi fatti/totali, `EndEstimateLine` riusata), Da decidere (`fase`=misurata, verdetto + «ricalcolato»
  con verdetto originale), Ultime decisioni (decisa/in_produzione, più recenti prima, produzione),
  Modello di riferimento (riquadro esistente), Valutazioni aperte (riquadro esistente), link alle pagine.
- Tolti dalla home: blocco in esecuzione/ultimo, blocchi in coda, varianti scartate, barra del giro,
  riquadro «Modifiche al counselor» (promosse/in prova). Restano nelle loro pagine.
- Pure helper in research-experiments.ts: `todaySummary`, `changeHref`, `linkedChangeId` (+ test).
- Modifiche: unica aggiunta, preselezione della scheda da `?modifica=<id>` (link dalla home).
- Menu: Oggi · Modifiche · Modelli · Chat · Valutazioni · Documentazione, 6 lingue; «Classifica» → «Modelli»
  (etichetta + titolo pagina). `/ricerca/classifica` invariato, nessun /ricerca/modelli aggiunto.
- Guida funzionalità + docs/design.md aggiornate.

## Verifiche
- node --test research-*.test.ts + header-navigation + orientation-flow: 119/119 verdi.
- tsc --noEmit: 0 errori (con next-env.d.ts temporaneo, file ignorato da git).
- eslint sui file toccati: pulito. npm run i18n:check: ok. make guidance-check: ok.

## Da confermare
- Selettore «Origine delle chat» (simulate/utenti) lasciato in home: lo schema non lo mostra.
- `ChangeBadge`/riquadro provvisorio non usato in «In corso»: nessun verdetto mostrato finché la misura gira.

## Blocchi e rischi
- Nessuno. node_modules nel worktree è un symlink al checkout principale (ignorato da git).
