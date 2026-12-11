# Handoff: feat/lean-models-page (Fetta 9c, #1225)

## Stato
Pronta per revisione: PR verso main con `Closes #1225`, non in bozza, non unita.

## Fatto
- Pagina Modelli (`/ricerca/classifica`): in alto tre risposte in ordine:
  1. «Quale modello usare» (GiroHeadline, stessa regola `tiedLeaders` della home);
  2. «Quanto è buono» (matrice modello × impostazione + riga «Le prove delle modifiche si leggono in Modifiche»),
     poi il grafico «Qualità contro velocità» (punteggio assoluto con intervallo), spostato dai Dettagli;
  3. «Si distinguono davvero?» (nuova regola pura `modelsDistinct` sugli intervalli `assoluto_min/max`
     già calcolati; stesse varianti di `tiedLeaders`; senza intervalli niente frase).
- «Dettagli» chiusi (`<details>`): per strumento, aree v3, dimensioni/griglia, forza, gravità,
  velocità, costi, tutti i numeri, metodo («Come si legge e limiti»).
- «Giri precedenti e modelli scartati» chiusi in fondo: delta col giro precedente, varianti
  scartate (tolte dalla testa del giro), nota + azione per le prove gemelle A/B (il pulsante
  «Prove A/B» non sta più nella barra dei filtri).
- Pagina da 1172 a ~455 righe: riquadri spostati senza riscriverli in
  `components/research/ModelDetails.tsx` e `components/research/ModelHistory.tsx`.
- i18n: blocco unico `models.*` dopo `leaderboard.subtitle`; nota di `leaderboard.details.note` aggiornata.
- Guida funzionalità: paragrafo «Pagina Modelli snella (#1225)».

## Verifiche
- `node --test --experimental-strip-types src/lib/research-*.test.ts`: 58/58 verdi dopo il merge di main (2 test nuovi).
- eslint sui file toccati: pulito. `npm run i18n:check`: passato.
- `tsc --noEmit`: nessun errore nei file toccati (solo gli errori `.png` di `guide-images.ts`/`guide-extra-images.ts`,
  dovuti a `next-env.d.ts` che manca nel worktree, preesistenti).
- `make guidance-check`: allineata.

## Da confermare
- Revisione: grafico punteggio con intervalli in testa (SpeedAbsolute spostato, non duplicato);
  merge di origin/main (#1224) senza conflitti.
- Nessun rimando dalla Documentazione: lo schema della sezione Modelli non lo prevede.

## Blocchi e rischi
- Nessuno. Script, backend e `queue.json` non toccati.
