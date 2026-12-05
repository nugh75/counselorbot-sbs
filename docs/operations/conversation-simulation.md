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
2. salta se è in esecuzione un job di `/home/nugh75/graphify-cron` (script `.sh`/`.py`), se la produzione
   ha usato Ollama negli ultimi 10 minuti (tabella `logs`, sola lettura) o se Ollama ha caricato un modello
   che non è nostro (né della coda, né lo studente, né di embedding, né `qwen3:0.6b` della privacy);
3. prende il primo blocco `pending` (o `running` rimasto da un'interruzione) con meno di 3 tentativi;
4. avvia il backend dev se non c'è già (salta se la porta 8002 è di un altro ambiente dev);
5. per un blocco di modello cambia il modello del preset 17 (Luz) **solo nel DB di test** e lo ripristina a `qwen4:latest` all'uscita;
6. esegue il blocco con un tetto di 45 minuti; le conversazioni già salvate restano e la volta dopo riprende dalle mancanti;
7. **scarto precoce**: dal 4° blocco finito di un modello in poi calcola le metriche aggregate delle sue
   conversazioni; se una soglia è superata, i suoi blocchi ancora `pending` diventano `skipped` con il
   motivo (in `queue.json` e nella sezione «Modelli scartati» del rapporto) e la coda passa al modello successivo;
8. rigenera `docs/audit/conversazioni-simulate.md`, committa i file nuovi o cambiati della sola cartella
   `docs/audit/conversazioni-simulate/` (percorso esplicito, solo sul branch `chore/conversation-simulation`,
   **nessun push**), poi ferma il backend dev se l'aveva avviato lui.

Soglie dello scarto precoce, in cima a `scripts/convsim-scheduled.sh` (modificabili):

| Variabile | Valore | Significato |
|---|---|---|
| `GATE_MIN_BLOCKS` | 4 | blocchi finiti prima di giudicare un modello |
| `MAX_BAD_TURNS` | 0.20 | turni senza testo visibile, di ripiego del backend o con errore |
| `MAX_FALLBACK` | 0.30 | chiamate servite da un altro modello |
| `MAX_GARBLED` | 0.05 | turni con testo corrotto o altri alfabeti |
| `MAX_AVG_CHARS` | 1400 | caratteri medi per turno (solo testo del modello) |
| `MAX_AVG_SECONDS` | 90 | secondi medi per turno |

Verifica a mano su un modello: `python3 scripts/simulate_conversations.py --gate docs/audit/conversazioni-simulate/modelli/<modello>`
(stampa i motivi, vuoto se passa). Per riprendere un modello scartato: rimettere i suoi blocchi `skipped` a `pending`.

Crontab (utente `nugh75`, niente sudo; evita 01:00-03:59 di graphify), **installato a mano dall'utente**
con `crontab -e`; punta allo script di questo worktree:

```cron
*/20 0,4-23 * * 6,0 /home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim/scripts/convsim-scheduled.sh # convsim
30 21 * * 1-5 /home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim/scripts/convsim-scheduled.sh # convsim
30 23 * * 1-5 /home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim/scripts/convsim-scheduled.sh # convsim
30 4 * * 1-5 /home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim/scripts/convsim-scheduled.sh # convsim
```

Un blocco dura in media 7 minuti (massimo 15 con qwen3.8/qwen3.5; i modelli grandi sono più lenti).
I commit restano locali: portarli sulla PR con `git push` quando servono.

## Leggere lo stato

```bash
cd ~/orca/workspaces/counselorbot-sbs/conversation-sim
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
