# Conversazioni simulate (audit dei prompt)

Studenti sintetici dialogano con i counselor attraverso gli endpoint reali del backend
**dev** (stesso envelope, contratti e canali della produzione); controlli deterministici
e un giudice LLM segnalano piaggeria, lunghezza, termini, tono. Rapporto:
`docs/audit/conversazioni-simulate.md`.

## Pezzi

| File | Ruolo |
|---|---|
| `scripts/dev-convsim-backend.sh` | backend del checkout in Docker su `127.0.0.1:8002`, DB `counselorbot_convsim_test` (solo tabelle di configurazione copiate dalla produzione), segreto `dev-local-only` |
| `scripts/simulate_conversations.py` | simulatore: personaggi, flussi, controlli, giudice, trascrizioni; `--summarize` rigenera il riepilogo |
| `scripts/convsim-scheduled.sh` | esegue **un** blocco della coda per volta (pensato per cron) |
| `docs/audit/conversazioni-simulate/queue.json` | coda e stato dei blocchi |
| `docs/audit/conversazioni-simulate/summary.md` | conteggi aggregati di tutte le conversazioni salvate |
| `docs/audit/conversazioni-simulate/<data>/`, `modelli/<modello>/` | trascrizioni `.md` e dati `.json`, una per conversazione |

Lo studente e il giudice usano OpenRouter `deepseek/deepseek-v4-flash` (serve
`OPENROUTER_API_KEY` in `~/counselorbot-sbs/.env`); costo tipico 0,001-0,003 USD a conversazione.
Nessun dato reale: studenti, taccuini e punteggi sono sintetici.

## Esecuzione programmata

Ogni esecuzione di `convsim-scheduled.sh`:

1. prende un lock (`.convsim/scheduled.lock`): due esecuzioni non si sovrappongono;
2. salta se la produzione ha usato Ollama negli ultimi 10 minuti (tabella `logs`, sola lettura);
3. prende il primo blocco `pending` (o `running` rimasto da un'interruzione) con meno di 3 tentativi;
4. avvia il backend dev se non c'è già (salta se la porta 8002 è di un altro ambiente dev);
5. per un blocco di modello cambia il modello del preset 17 (Luz) **solo nel DB di test** e lo ripristina a `qwen4:latest` all'uscita;
6. esegue il blocco con un tetto di 45 minuti; le conversazioni già salvate restano e la volta dopo riprende dalle mancanti;
7. rigenera `summary.md` (e rigiudica le conversazioni giudicate con una rubrica precedente), poi ferma il backend dev se l'aveva avviato lui.

Crontab proposto (utente `nugh75`, niente sudo; evita 01:00-03:00 di graphify). **Da installare
a mano** con `crontab -e` dopo l'ok:

```cron
30 21 * * * /home/nugh75/counselorbot-sbs/scripts/convsim-scheduled.sh # convsim
30 23 * * * /home/nugh75/counselorbot-sbs/scripts/convsim-scheduled.sh # convsim
30 4 * * * /home/nugh75/counselorbot-sbs/scripts/convsim-scheduled.sh # convsim
```

Il percorso è quello del checkout principale: le trascrizioni si accumulano lì come file non
committati e vanno portate in una PR quando servono.

## Leggere lo stato

```bash
cd ~/counselorbot-sbs
jq -r '.blocks[] | "\(.status)\t\(.attempts)\t\(.id)\t\(.note)"' docs/audit/conversazioni-simulate/queue.json
tail -20 .convsim/scheduled.log          # una riga per evento: skip, blocco, esito
cat docs/audit/conversazioni-simulate/summary.md
```

## Fermare

- Sospendere: commentare le righe `# convsim` con `crontab -e` (o `crontab -l | grep -v '# convsim' | crontab -`).
- Interrompere un blocco in corso: `pkill -f simulate_conversations.py; docker stop counselorbot-convsim-backend`.
  Il blocco resta `running` e la prossima esecuzione lo riprende; il preset 17 torna a `qwen4:latest`
  grazie al trap, altrimenti a mano:
  `docker exec counselorbot_postgres psql -U "$POSTGRES_USER" -d counselorbot_convsim_test -c "UPDATE model_presets SET model='qwen4:latest' WHERE id=17"`.
- Rilanciare un blocco: `status` a `pending`, `attempts` a 0 e cancellare i suoi `.json`.
- Eliminare il DB di test: `docker exec counselorbot_postgres dropdb -U "$POSTGRES_USER" counselorbot_convsim_test`
  (lo ricrea il primo avvio).

## A mano

```bash
set -a; source ~/counselorbot-sbs/.env; set +a
ENV_FILE=~/counselorbot-sbs/.env bash scripts/dev-convsim-backend.sh &      # backend dev
python3 scripts/simulate_conversations.py --only QSA --channels local --personas confuso --turns 1
python3 scripts/simulate_conversations.py --summarize
python3 scripts/simulate_conversations.py --self-test
docker stop counselorbot-convsim-backend
```

## Limiti

- L'indice RAG del backend dev è vuoto: le risposte non usano il recupero documentale della produzione.
- ZTPI simula solo T1 e il profilo bilanciato (non T2-T5); FILO e chat libera fanno 3 turni per `--turns`.
- Il giudice è un modello economico: i conteggi deterministici (`sycophancy`, `disclaimers`, ...) vanno letti accanto ai suoi.
