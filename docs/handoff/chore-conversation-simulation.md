# Handoff — chore/conversation-simulation (s17)

Obiettivo: simulare conversazioni con i prompt nuovi (#1131, #1133) e dare i dati per
valutare piaggeria, lunghezza, termini e tono. Decisioni dell'utente (2026-12-05): solo
modelli locali, niente giudice LLM, rapporto solo dati, valutazione e proposte in chat,
prove programmate la sera un blocco per volta, crontab solo proposto.

## Stato
- Procedura: `docs/operations/conversation-simulation.md` (coda, lock, stato, arresto, crontab proposto).
- Coda `docs/audit/conversazioni-simulate/queue.json`: prima i modelli locali su QSA completo
  (brevissimo + confuso, seme 17), poi la matrice locale degli strumenti.
- Rapporto dati: `docs/audit/conversazioni-simulate.md` (rigenerato a ogni blocco).
- Prime prove con API (studente e giudice OpenRouter): `docs/audit/conversazioni-simulate/riferimento-api/`.

## Con e senza ragionamento (s18, 2026-12-05)
- Decisione dell'utente: rifare le prove con il ragionamento dei modelli locali acceso e spento.
- Coda: campo `reasoning` on|off per blocco; `off` = `disable_thinking` sul preset 17 del DB di test, uscita in
  `modelli/<modello>-off/`. I 49 blocchi fatti prima valgono come `on` (tetto locale 2048, spento nelle presentazioni).
- Rapporto: righe modello · ragionamento · strumento, nuova colonna `reasoning_only` (tentativi con solo ragionamento /
  tentativi con esito); scarto precoce per coppia modello + variante.
- In coda: prima gemma4:12b/e4b e qwen3.8 con la variante mancante, poi i quattro grandi in entrambe le varianti (251 blocchi).

## Spunti per la valutazione in chat (dalle prove di riferimento, da verificare sui dati locali)
- Lunghezza: `RESPONSE_LENGTH_PROFILES["medium"]` in `backend/chat_logic.py:284` impone 110-260 parole
  (minimo compreso) e il client manda `medium` di default; il contratto chiede 2-4 frasi (`EXPLAIN_AND_CHECK`,
  `backend/prompt_contract.py:47`): le due regole si contraddicono.
- Frase di orientamento a ogni turno: `backend/prompts/guided_choice_directive.md:2` («In EVERY visible reply,
  weave in one short, natural orientation sentence») e riga 6 («Orientation is for every reply»).
- Piaggeria: la direttiva `[ORIENTATION]` (`backend/chat_logic.py:707-712`, default in `backend/prompt_config.py:1662`)
  vieta le aperture rituali e la lode in chiusura, non la lode a metà turno («hai colto», «esempio perfetto»);
  le intro chiedono «Welcome the student warmly» (`backend/prompt_config.py:2534`, `:2967`, `backend/prompts/score_based_intro_flow.md:1`)
  e «Mention positively» (prompt DB dello step `intro`); la persona di Luz dice «Warm, curious tone».
- Disclaimer e «non è X, ma Y»: vietati in `NO_DISCLAIMERS`/`NO_FORMULAS` (`backend/prompt_contract.py:69-79`)
  ma ricompaiono («non un test, non un voto, ma un'occasione»).
- Genere: la direttiva `[REGISTER]` (`backend/chat_logic.py:691`) non dice nulla sul genere: «sei pronto», «ti sei accorto».
- Anglicismi: il pulsante si chiama «Step successivo» e le intro lo citano; qwen4 locale perde caratteri cinesi
  («过程izza») e parole incollate.
- Errori di fatto: deepseek ha scritto «Futuro (6/9)» con punteggio vero 3/9 (controllo `score_errors`).

## Comandi
    bash scripts/convsim-scheduled.sh                          # un blocco, come cron
    jq -r '.blocks[] | "\(.status)\t\(.id)"' docs/audit/conversazioni-simulate/queue.json
    python3 scripts/simulate_conversations.py --summarize      # rapporto dai dati salvati
    python3 -m unittest discover -s scripts/tests -p test_simulate_conversations.py

## Aperto
- Confrontare on/off quando le varianti dei tre modelli piccoli sono complete (lunghezza, `reasoning_only`, `canned_fallback`, tempi).
- Valutazione e proposte di modifica dei prompt in chat, poi rilanciare la coda e confrontare.
- L'indice RAG dev è vuoto: le risposte non usano il recupero documentale della produzione.
