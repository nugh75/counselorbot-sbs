# Conversazioni simulate (audit dei prompt)

Studenti sintetici dialogano con il counselor Luz sul **canale locale** attraverso gli
endpoint reali del backend **dev** (stesso envelope e contratti della produzione). Solo
modelli locali: lo studente è un modello Ollama piccolo, niente chiamate API, niente giudice
LLM. Controlli deterministici (lunghezza, domande, piaggeria e disclaimer da lista, parole
straniere e testo corrotto, punteggi sbagliati, ID visibili, maschile di default, frase di
orientamento ripetuta, taccuino a ogni turno). Il rapporto `docs/audit/conversazioni-simulate.md`
è solo dati con i link alle trascrizioni: la valutazione si fa in chat.

## Pezzi

| File | Ruolo |
|---|---|
| `scripts/dev-convsim-backend.sh` | backend del checkout in Docker su `127.0.0.1:8002`, DB `counselorbot_convsim_test` (solo tabelle di configurazione copiate dalla produzione), segreto `dev-local-only` |
| `scripts/simulate_conversations.py` | simulatore: personaggi, flussi, controlli, trascrizioni; `--summarize` rigenera il rapporto |
| `scripts/convsim-scheduled.sh` | esegue **un** blocco della coda per volta (pensato per cron) |
| `docs/audit/conversazioni-simulate/queue.json` | coda e stato dei blocchi |
| `docs/audit/conversazioni-simulate.md` | rapporto: tabella modello × strumento con i controlli e i link |
| `docs/audit/conversazioni-simulate/modelli/<modello>/`, `matrice/` | trascrizioni `.md` e dati `.json`, una per conversazione |
| `docs/audit/conversazioni-simulate/riferimento-api/` | prime prove con studente e giudice via API: riferimento, non aggregate |

Lo studente usa Ollama `qwen3.5:9b` (`CONVSIM_STUDENT_MODEL`) su `http://host.docker.internal:11434`
(`CONVSIM_OLLAMA`) con `keep_alive: 0`, così lascia subito la GPU al modello del counselor.
Nessun dato reale: studenti, taccuini e punteggi sono sintetici.

## Esecuzione programmata

Ogni esecuzione di `convsim-scheduled.sh`:

1. prende un lock (`.convsim/scheduled.lock`): due esecuzioni non si sovrappongono;
2. salta se la produzione ha usato Ollama negli ultimi 10 minuti (tabella `logs`, sola lettura);
3. prende il primo blocco `pending` (o `running` rimasto da un'interruzione) con meno di 3 tentativi;
4. avvia il backend dev se non c'è già (salta se la porta 8002 è di un altro ambiente dev);
5. per un blocco di modello cambia il modello del preset 17 (Luz) **solo nel DB di test** e lo ripristina a `qwen4:latest` all'uscita;
6. esegue il blocco con un tetto di 45 minuti; le conversazioni già salvate restano e la volta dopo riprende dalle mancanti;
7. rigenera `docs/audit/conversazioni-simulate.md`, poi ferma il backend dev se l'aveva avviato lui.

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
cat docs/audit/conversazioni-simulate.md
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
bash scripts/convsim-scheduled.sh                                          # un blocco della coda, come cron
# più blocchi di fila, staccati dal terminale; `touch .convsim/stop` chiude il giro dopo il blocco in corso:
rm -f .convsim/stop; setsid nohup bash -c 'for i in $(seq 40); do [ -e .convsim/stop ] && break; bash scripts/convsim-scheduled.sh; sleep 30; done' >/dev/null 2>&1 </dev/null &
# oppure un singolo scenario:
ENV_FILE=~/counselorbot-sbs/.env bash scripts/dev-convsim-backend.sh &      # backend dev
python3 scripts/simulate_conversations.py --only QSA --personas confuso --turns 1
python3 scripts/simulate_conversations.py --summarize
python3 scripts/simulate_conversations.py --self-test
docker stop counselorbot-convsim-backend
```

## Limiti

- L'indice RAG del backend dev è vuoto: le risposte non usano il recupero documentale della produzione.
- Copertura: QSA, QSAr, ZTPI, QAP, QPCS, QPCC, SAVICKAS, RIASEC con il percorso guidato completo (passi in
  `FLOWS`, presi da `guided_steps` del DB di test il 2026-12-05) e punteggi sintetici plausibili; FILO
  (Riprendi il filo) e chat libera fanno 3 turni per `--turns`. Un blocco della coda è una conversazione.
- Lo studente simulato scrive un messaggio per passo (`--turns 1`): il percorso non fa approfondimenti lunghi.
- I controlli sono liste e regole: segnalano dove guardare, la lettura delle trascrizioni resta necessaria.
- Il modello del counselor nei blocchi di modello cambia solo nel DB di test; i ripieghi (`fallback`) contano le chiamate servite da un altro modello.
