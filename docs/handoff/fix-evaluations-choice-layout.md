# Handoff: fix-evaluations-choice-layout

## Stato
Fix fatto, verifiche verdi, PR aperta.

## Fatto
- Con una sola azione (single o multi) la domanda è intestazione unica; le voci sono scelte
  (`radiogroup`/`radio` per single, `group`/`checkbox` per multi, `aria-checked`).
- Con due azioni resta il layout per voce. Payload e API invariati.
- Guida funzionalità aggiornata (sezione Valutazioni).

## Verifiche
lint (0 errori), tsc (solo errori preesistenti immagini guida), guidance-check, test lib: ok.

## Prossimi passi
Commit, PR non in bozza, item-add board 5.

## Blocchi e rischi
Istanza di test da riallineare/ricostruire da test-env per vedere la correzione.
