# Handoff: feat/twins-out-of-matrix (#1211, fetta 4)

## Stato
PR aperta verso main, da rivedere e unire dal Timoniere.

## Fatto
- `scripts/leaderboard_giri.json`: titolo, data, descrizione dei giri (prima nel codice). Giro non elencato → «Giro vN»; file assente o rotto → nessun crash.
- `scripts/leaderboard_rows.py`: ruolo `base`/`gemella` per cartella (`load_roles`, `role`). Gemella = `dopo` in una coppia degli `esperimento.json`, oppure fuori da ogni giro, oppure suffisso non elencato in `base` del suo giro (v4: solo `v4-base`). Cartelle senza `-x-` (v1) sempre base. Blocco di coda con `ruolo` vince; queue.json invariato.
- Righe gemelle: `giro: null`, `ruolo`, `esperimento`; elenco `gemelle` a parte; escluse da `giri[].avanzamento`.
- Pagina Classifica: riga «Le prove delle modifiche si leggono in Modifiche →» sotto la matrice (it/en).
- Docs: conversation-simulation.md, funzionalita-counselorbot.md.
- Test backend `test_research_rounds.py`: falliva già su main (v5 elencato); ora usa v99.

## Verifiche
- `python3 scripts/leaderboard_rows.py --self-test` ok; self-test di experiment_rows.py e chat_index.py ok.
- Sui dati reali (sola lettura): v4 da 18 a 3 righe; 20 gemelle.
- pytest tests/test_research_rounds.py 2 passed; node --test research-leaderboard 15 passed.
- tsc: solo errori TS2307 sui PNG (manca next-env.d.ts generato nel worktree), nessuno nei file toccati; eslint ok; i18n:check ok; make guidance-check ok.

## Da confermare
- `v4-tappe` è solo «prima» (mai «dopo»): per avere 3 righe serve `base: ["v4-base"]` nel file giri.
- v5: unica cartella `v5-unadomanda` è «dopo» di 2026-12-11-una-domanda → gemella; il giro v5 sparisce dalla matrice/selettore finché non ha righe base.
- Le cartelle v1 senza `-x-` (es. gemma4_12b-off, …-lettura) sono «dopo» di esperimenti del 05/12 ma restano base per non svuotare lo storico v1.
- `gemelle` non è passato dal backend (research_library seleziona le chiavi): la pagina non lo usa.

## Passi manuali dopo il merge
- Installare nel worktree dati anche `scripts/leaderboard_giri.json` accanto a `leaderboard_rows.py` (senza file: titoli «Giro vN», v3-ripresa confluisce in v3, v4-tappe resta in matrice).
