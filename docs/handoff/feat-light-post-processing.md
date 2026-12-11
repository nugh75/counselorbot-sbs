# Handoff — feat/light-post-processing (#1215, fetta 6 riordino test)

## Stato
PR aperta verso main, da rivedere e unire dal Timoniere. Script nuovo da installare a mano nel worktree dati.

## Fatto
- Misura dal log reale (213 blocchi): simulazione mediana 319 s, dopo-lavoro 296 s; etichette 276 s,
  rapporto+gate 11 s, righe Modifiche 7 s, righe Modelli/indice/lettore/commit ~1 s.
- `scripts/convsim-scheduled.sh`: passi leggeri a ogni blocco (Modelli, Modifiche, indice chat, commit);
  pesanti (rapporto, etichette, lettore chat) a fine gruppo = cartella `out` senza blocchi prendibili,
  e sempre a coda vuota. Arretrato in `.convsim/post-work-pending` (svuotato solo se etichette e
  lettore riescono). Durata di ogni passo nel log + riga `post-work light|heavy: N s`.
- Commit del runner: anche `docs/audit/conversazioni-simulate.md` e `docs/audit/esperimenti/modifiche.json`.
- `CONVSIM_ROOT` (solo test) sostituisce la radice; `PICKABLE` condiviso tra scelta del blocco e gruppo.
- Riga `committed <id>` invariata (la legge experiment_rows.py per la stima di fine).
- `scripts/tests/test_convsim_scheduled.py`: prova a secco con repo git finto e script/comandi finti.
- Doc: `docs/operations/conversation-simulation.md` § «Dopo-lavoro».
- Revisione: etichette incrementali → risparmio reale ~45 s/blocco (~7% del giro), non metà del giro.
  Recupero periodico ogni `CONVSIM_POST_WORK_EVERY` blocchi (default 8). Timeout etichette con SIGINT
  (SIGTERM perdeva i confronti di `coppie.json` fatti fino a lì: un recupero lungo non sarebbe mai finito).

## Verifiche
- `python3 -m pytest scripts/tests/test_convsim_scheduled.py -q` → 6 passed; mutazioni (pesante sempre,
  arretrato mai svuotato, modifiche.json fuori dal commit) → i test falliscono.
- `bash -n` ok; shellcheck non installato (non eseguito); `make guidance-check` ok.

## Prossimi passi
- Dopo il merge: aggiornare lo script nel worktree dati (lo fa il Timoniere).
- Nel worktree dati `docs/audit/esperimenti/modifiche.json` e il rapporto sono modificati da giorni: il primo
  commit del nuovo runner li includerà.

## Rischi
- I numeri dalle etichette in Modelli/Modifiche restano indietro al massimo 8 blocchi.
- Un recupero di 8 blocchi v5 può superare 30 min: si interrompe, salva, e riprende al blocco dopo.
- Etichette che falliscono sempre → si ritentano a ogni blocco (come oggi).
