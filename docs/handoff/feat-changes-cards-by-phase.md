# Handoff — feat/changes-cards-by-phase (Fetta 9b, #1222)

## Stato
Fatto, PR aperta verso main (non in bozza). Seconda PR di tre: la pagina Modelli NON è qui.

## Fatto
- `/ricerca/modifiche`: schede raggruppate per fase (in misura → da decidere → decise → in produzione
  → in coda), gruppi vuoti nascosti, fila di filtri «fase (N)» + «Tutte» (schema riordino-test.md §3).
- Scheda chiusa: verdetto o «Risultato provvisorio (N blocchi su M)» neutro (`ChangeBadge`), data/PR,
  titolo (pulsante che apre), `cosa_cambia` su una riga, «verdetto su N coppie su M», «ricalcolato»
  + verdetto originale, fine prevista se in misura, decisione + motivo se decisa, «in produzione dal…».
- Tabella dello schema (revisione PR): riga per coppia, colonna per criterio (`experiments.short.*`),
  cella `compactMeasure` («prima → dopo» senza conteggi; confronto = quota vinta sulla dimensione) +
  freccia `criterionArrow` (esito a tre valori, verso del lato buono), parole dell'intervallo in
  title/sr-only e visibili a scheda aperta; «fermata»/«pochi dati» neutri; colori solo a verdetto dato.
  Riga sotto: regola prima/dopo + [scheda] (apre) + [chat] (gemelle della prima coppia).
- Scheda aperta: `ChangeDetail` di prima (VerdictPanel con coppie, criteri, link chat gemelle; scheda;
  esempio; numeri e grafici; avvisi), solo senza il titolo ripetuto.
- Riga in alto: «dati delle HH:MM, prossimo aggiornamento verso le HH:MM» + aggiornato alle + blocco
  in corso. La stima di fine generale non ripete più ora dati/prossimo aggiornamento.
- `?modifica=<id>` apre quella scheda e ci scorre; la base attuale apre e scorre alla scheda.
- Storia dei giri e «Come si aggiunge una modifica» in fondo, chiuse (`Fold`). Base attuale invariata.
- Helper puri in research-experiments.ts: `PHASE_ORDER`, `phaseGroups`, `dataFreshness` (+ test);
  file vecchi senza `fase` usano `changePhase`.
- Testi nuovi IT/EN in i18n-research.ts (le uniche lingue del file). Guida funzionalità aggiornata.

## Verifiche
- node --test research-*.test.ts: 55/55 verdi (dopo merge di origin/main).
- tsc --noEmit: 0 errori (con next-env.d.ts temporaneo, file ignorato da git).
- eslint sui file toccati: pulito. npm run i18n:check: ok. make guidance-check: ok.

## Da confermare
- [chat] porta alle gemelle della prima coppia; le altre coppie dalla scheda aperta.
- «Base attuale» lasciata aperta sotto i gruppi (lo schema non la cita).

## Blocchi e rischi
- Nessuno. node_modules nel worktree è un symlink al checkout principale (ignorato da git).
