# Handoff: feat/experiment-command (fetta 8, #1219)

## Stato
PR aperta verso main, da rivedere dal Timoniere. Script da installare nel worktree dati dopo il merge (a giro v5 finito).

## Fatto
- `scripts/esperimento.py` (solo libreria standard): `nuovo`, `criteri`, `accoda`, `chiudi`, `archivia`, `--self-test`.
  Lock del runner (`.convsim/scheduled.lock`, flock con `--attesa`), scritture atomiche (temp + rename).
- Coda divisa: `queue_blocks()` legge `queue-archivio.json` + `queue.json` (id doppio contato una volta). Lo usano
  `experiment_rows.py`, `leaderboard_rows.py`, `simulate_conversations.py --summarize`, `render_conversations.py`,
  `build_round_queue.py` (dedup); il runner legge l'archivio per la lista dei modelli e lo scarto precoce.
  Backend e sito leggono solo file derivati (modifiche.json, classifica-righe.json): invariati.
- Più semi: seme ≠ 17 → `<…>-s<seme>.json` e `seed` nella chat; «già fatto» per seme. Il lettore delle chat
  distingue i semi (e ora legge il seme anche nei blocchi con `--stream`: bug registrato nel Diario).
- Doc: `docs/operations/conversation-simulation.md`, sezione «Un esperimento dall'inizio alla fine».

## Verifiche
- `python3 -m pytest scripts/tests -q`: 46 passed (nuovi: test_esperimento.py 11, runner con archivio 1).
- Self-test ok: esperimento, experiment_rows, leaderboard_rows, label_decisions, simulate_conversations,
  build_round_queue, render_conversations. `make guidance-check` ok.
- Copia della coda reale (1055 blocchi) in cartella temporanea: spostati 1034, lettori identici prima/dopo.

## Prossimi passi
- Dopo il merge e a giro v5 finito: installare gli script nel worktree dati, poi `archivia --dry-run` e `archivia`.
- README degli esperimenti (solo nel worktree dati): aggiungere il rimando al comando.

## Blocchi e rischi
- Da confermare: `riduzione_min` obbligatoria per i criteri principali; `archivia` tiene in coda i blocchi
  `failed` e quelli di esperimenti ancora `in_prova`; sottocomando `criteri` per correggere prima del primo blocco.
- Il runner non usa ancora `esperimento`/`ruolo` per pescare: pesca in ordine di coda come prima.
