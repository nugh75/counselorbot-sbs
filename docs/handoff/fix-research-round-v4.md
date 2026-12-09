# Handoff — Ricerca mostra il giro v4 (#1178)

Agente: s12-v4-pagine · branch `fix/research-round-v4` · task 009112be

## Stato
Completo nel codice: riconoscimento giri generico, filtro Chat dinamico, test.
Resta la rigenerazione degli indici nel worktree dati e il verdetto del giro.

## Fatto
- `scripts/leaderboard_rows.py`: `giro()` legge il giro dal suffisso cartella
  (`v4-nofollowup` → `v4`, `v3-ripresa` resta sé, gemelle → null); `round_entries()`
  costruisce i giri dai progressi della coda + storici v1/v2, dal più recente. Giri
  v4/v5 senza codice; `progress()` non è più limitato a `GIRI`.
- `scripts/chat_index.py`: indice chat eredita il giro generico (`v4`);
  self-test con cartella `…-x-v4-nofollowup`.
- `frontend/src/lib/research-chats.ts`: `chatRounds()` elenca i giri presenti
  nell'indice dal più recente; pagina Chat filtra con le voci dinamiche.
- `frontend/src/lib/i18n-research.ts`: chiave `chats.filter.giroRound`.
- `backend/tests/test_research_rounds.py`: guardia CI sul riconoscimento v4/v5.
- Guida funzionalità aggiornata (Classifica e Chat).

## Verifiche
- `python3 scripts/leaderboard_rows.py --self-test` e `scripts/chat_index.py --self-test` ok.
- `pytest backend/tests/test_research_rounds.py backend/tests/test_research_library.py` → 38 passati.
- Frontend: test lib research verdi; lint e tsc da eseguire prima della PR.
- `make guidance-check` da eseguire prima della PR.

## Prossimi passi
- Dopo il merge, nel worktree dati sotto flock:
  `flock .convsim/scheduled.lock python3 scripts/leaderboard_rows.py && python3 scripts/experiment_rows.py && python3 scripts/chat_index.py`
  (il runner cron rigenera già ogni 5 min; nessun commit qui).
- Timoniere: rebuild frontend di test; v4 selezionabile in Classifica, filtrato in Chat,
  4 schede v4 in Modifiche con avanzamento.

## Blocchi e rischi
- Nessun interruttore: è una correzione di visualizzazione, non un cambio di prodotto.
- I file indice sono nel worktree dati, non in questo repo: qui cambia solo il codice.
