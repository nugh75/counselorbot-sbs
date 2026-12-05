# Handoff — chore/conversation-simulation (s17)

Obiettivo: simulare conversazioni con i prompt nuovi (#1131, #1133), trovare
piaggeria, lunghezza, termini, tono; proporre modifiche ai prompt SENZA applicarle.

## Stato
- `scripts/dev-convsim-backend.sh`: DB `counselorbot_convsim_test` (solo tabelle di
  configurazione copiate dalla produzione, niente utenti/log/risultati) + backend del
  worktree montato nell'immagine backend (Python 3.12), solo su 127.0.0.1:8002.
  Il venv condiviso `~/counselorbot-sbs/backend/.venv` è Python 3.10: non avvia il backend.
- `scripts/simulate_conversations.py`: studenti sintetici (6 personaggi), payload
  identico al client web (response_length medium, reasoning standard), controlli
  deterministici + giudice LLM, trascrizioni in `docs/audit/conversazioni-simulate/<data>/`.
- Canali: locale = Luz (27, ollama qwen4); API = Elena (4, openrouter deepseek-v4-flash).
  DeepSeek diretto risponde 402 (credito finito): Marco/Teo cadrebbero sul ripiego.
- Studente e giudice: OpenRouter `deepseek/deepseek-v4-flash`, ragionamento spento.
- Rapporto: `docs/audit/conversazioni-simulate.md` (proposte prima/dopo, non applicate).

## Comandi
    ENV_FILE=~/counselorbot-sbs/.env bash scripts/dev-convsim-backend.sh   # avvio
    set -a; source ~/counselorbot-sbs/.env; set +a
    python3 scripts/simulate_conversations.py --turns 2                     # matrice
    python3 -m unittest discover -s scripts/tests -p test_simulate_conversations.py
    docker stop counselorbot-convsim-backend                                # arresto

## Aperto
- Applicare le proposte del rapporto dopo l'ok dell'utente, poi rilanciare la
  matrice e confrontare `summary.md`.
- L'indice RAG dev è vuoto: le risposte non usano il recupero documentale della produzione.
