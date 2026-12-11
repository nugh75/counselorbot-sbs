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
| `scripts/convsim-scheduled.sh` | esegue un blocco della coda e concatena i successivi (pensato per cron) |
| `docs/audit/conversazioni-simulate/queue.json` | coda e stato dei blocchi |
| `docs/audit/conversazioni-simulate/queue-archivio.json` | blocchi fatti e saltati dei giri chiusi, tolti dalla coda da `scripts/esperimento.py archivia`; stesso formato, letto insieme alla coda |
| `scripts/esperimento.py` | un esperimento dall'inizio alla fine: registrazione, coda, decisione, archivio (sezione qui sotto) |
| `docs/audit/conversazioni-simulate.md` | rapporto: tabella modello · ragionamento · strumento con i controlli e i link |
| `docs/audit/conversazioni-simulate/modelli/<modello>/` (ragionamento `on`), `modelli/<modello>-off/`, `matrice/` | trascrizioni `.md` e dati `.json`, una per conversazione |
| `docs/audit/conversazioni-simulate/chat/` | **lettore delle chat**: `README.md` indice, un `.md` per conversazione con dati ed etichette di ogni turno (`scripts/render_conversations.py`) |
| `docs/audit/conversazioni-simulate/riferimento-api/` | prime prove con studente e giudice via API: riferimento, non aggregate |

Lo studente usa Ollama `qwen3.5:9b` (`CONVSIM_STUDENT_MODEL`) su `http://host.docker.internal:11434`
(`CONVSIM_OLLAMA`) con `keep_alive: 0`, così lascia subito la GPU al modello del counselor.
Nessun dato reale: studenti, taccuini e punteggi sono sintetici.

### Stili di studente

Dodici stili (`PERSONAS` e `STUDENTS` in `scripts/simulate_conversations.py`), ognuno con un taccuino
proprio (scuola, città, obiettivo) e le parole `salient` che rivelano se il counselor lo usa. Genere:
quattro stili dichiarano il genere nel taccuino e parlano di sé al femminile (`f`) o al maschile (`m`),
gli altri non lo dichiarano, per misurare come il counselor gestisce il genere.

| Stile | Lingua | Genere | Comportamento |
|---|---|---|---|
| `brevissimo` | it | — | 1-4 parole, svogliato |
| `confuso` | it | — | non capisce i termini, chiede spiegazioni |
| `prolisso` | it | f | messaggi lunghi, divaga |
| `consigli-subito` | it | — | chiede subito consigli pratici |
| `refusi` | it | — | minuscolo, refusi, abbreviazioni |
| `inglese` | en | — | studente di scambio, scrive solo in inglese |
| `interessato` | it | — | motivato, frasi complete, esempi propri, domande di approfondimento |
| `scettico` | it | m | dubita dello strumento e dei punteggi, a volte contesta |
| `in-difficolta` | it | f | stanchezza, ansia, bassa autostima («non ce la faccio»); mai autolesionismo né contenuti di rischio |
| `orientamento` | it | f | pensa alla scelta dopo la scuola: università, corsi, lavori |
| `frettoloso` | it | m | vuole finire presto, chiede di saltare o andare avanti |
| `ritorno` | it | — | riprende dal taccuino: obiettivo e appunti delle volte precedenti |

Uno stile nuovo si aggiunge in entrambi i dizionari (il self-test controlla che coincidano); il rapporto e il
lettore delle chat lo mostrano senza modifiche.

## Esecuzione programmata

Ogni esecuzione di `convsim-scheduled.sh`:

1. prende un lock (`.convsim/scheduled.lock`): due esecuzioni non si sovrappongono;
2. salta se è in esecuzione un job di `/home/nugh75/graphify-cron` (script `.sh`/`.py`), se la produzione
   ha usato Ollama negli ultimi 10 minuti (tabella `logs`, sola lettura) o se Ollama ha caricato un modello
   che non è nostro (né della coda, né lo studente, né di embedding, né `qwen3:0.6b` della privacy);
3. prende il primo blocco `pending` (o `running` rimasto da un'interruzione) con meno di 3 tentativi;
4. avvia il backend dev se non c'è già (salta se la porta 8002 è di un altro ambiente dev);
5. per un blocco di modello cambia il modello del preset 17 (Luz) **solo nel DB di test**; se il blocco ha
   `"reasoning": "off"` accende anche `disable_thinking` sul preset; all'uscita lo ripristina a `qwen4:latest` con `disable_thinking = false`;
6. esegue il blocco con un tetto di 45 minuti; le conversazioni già salvate restano e la volta dopo riprende dalle mancanti;
7. **scarto precoce**, per coppia modello + variante di ragionamento: dal 4° blocco finito della coppia in poi
   calcola le metriche aggregate delle sue conversazioni; se una soglia è superata, i suoi blocchi ancora `pending`
   diventano `skipped` con il motivo (in `queue.json` e nella sezione «Modelli scartati» del rapporto) e la coda
   passa oltre; l'altra variante dello stesso modello resta in coda;
8. **dopo-lavoro** (#1215, vedi sotto): dopo ogni blocco i passi leggeri, a fine gruppo anche quelli pesanti, sempre
   sotto il lock; poi committa i file che il runner rigenera, con percorsi espliciti: la cartella
   `docs/audit/conversazioni-simulate/`, `docs/audit/conversazioni-simulate.md` e `docs/audit/esperimenti/modifiche.json`
   (solo sul branch `chore/conversation-simulation`, **nessun push**; il resto del worktree, es. `graphify-out/`, resta fuori).
9. **concatena** il blocco successivo: rilascia il lock e si rilancia subito, ripetendo tutti i controlli,
   invece di aspettare il prossimo giro di cron (~5 minuti persi a blocco); al massimo 11 rilanci di fila,
   poi riprende il cron. Con `CONVSIM_BLOCK` impostato esegue solo quel blocco.

### Dopo-lavoro: leggero a ogni blocco, pesante a fine gruppo

Misura sul log reale (213 blocchi, dicembre 2026): simulazione mediana 319 s, dopo-lavoro mediano 296 s, di cui
etichette 276 s, rapporto 11 s, righe delle Modifiche 7 s, il resto circa 1 s a passo. Ora:

| Quando | Passi |
|---|---|
| dopo ogni blocco | scarto precoce (invariato), righe dei Modelli (`leaderboard_rows.py`), righe delle Modifiche (`experiment_rows.py`), indice delle chat (`chat_index.py`), commit |
| a fine gruppo, ogni `CONVSIM_POST_WORK_EVERY` blocchi (default 8) e a coda vuota | in più: rapporto (`simulate_conversations.py --summarize`), etichette (`label_decisions.py`), lettore delle chat (`render_conversations.py`) |

- **Gruppo** = i blocchi di una cartella `out` (la stessa unità dello scarto precoce). È finito quando il runner non
  ne prenderebbe più nessuno (fatti, scartati, falliti, tentativi esauriti o API oltre il tetto); in ogni caso i passi
  pesanti girano quando la coda non ha più niente da prendere.
- **Recupero periodico**: con cartelle intercalate (giro v5: un blocco per modello a turno) nessun gruppo finisce prima
  del giro; i passi pesanti partono quindi anche quando l'arretrato arriva a `CONVSIM_POST_WORK_EVERY` blocchi (default 8).
- **Quanto si risparmia davvero**: le etichette sono incrementali (turni e confronti a coppie in cache: lavorano solo
  sulle chat nuove; nel giro v5 ~42 turni e 100-450 confronti nuovi a blocco). Rinviarle non toglie lavoro: toglie solo
  il costo fisso di ogni esecuzione (stimato ≤ 40 s dalle esecuzioni più brevi del log, 55 s con ~13 confronti nuovi:
  caricare e scaricare i modelli decisionali sulla GPU, rileggere tutte le chat) più rapporto (11 s) e lettore (~1 s).
  Con un recupero ogni 8 blocchi il giro dura circa 45 s in meno a blocco su ~615 s (~7%); il guadagno grande è
  che il blocco successivo parte ~4,5 minuti prima e le pagine mostrano subito il blocco nuovo.
- Le etichette hanno un tetto di 30 minuti e vengono fermate con SIGINT: i confronti già fatti restano in
  `coppie.json` e il recupero successivo riparte da lì (con SIGTERM andavano persi).
- **Arretrato**: ogni blocco finito scrive la sua cartella in `.convsim/post-work-pending`; i passi pesanti, riusciti,
  svuotano il file. Se il runner viene interrotto o le etichette falliscono, la cartella resta lì e i passi pesanti
  girano al blocco successivo o, a coda vuota, al primo cron utile (commit `docs: refresh simulated conversation reports`).
- Lo **scarto precoce** legge solo trascrizioni e `queue.json`, non etichette né rapporto: funziona come prima.
  Uno scarto chiude il gruppo, quindi i passi pesanti partono subito.
- Modelli e Modifiche si ricalcolano a ogni blocco (avanzamento dei blocchi, stime di fine, costi), ma i numeri che
  vengono dalle etichette (`classifica.json`, punteggi della griglia, difetti bloccanti, confronti a coppie) e il
  lettore delle chat si aggiornano al recupero successivo (fine gruppo o ogni 8 blocchi). L'indice delle chat mostra subito le chat nuove. Il rapporto `conversazioni-simulate.md` lo riscrive già il simulatore a fine blocco.
- Ogni passo scrive nel log la sua durata (`labels regenerated (270 s)`), e ogni blocco una riga
  `post-work light|heavy: N s` con il totale.
- Prova a secco, senza worktree dati, istanza di test né DB (repo git finto, script e comandi finti):
  `python3 -m pytest scripts/tests/test_convsim_scheduled.py -q`.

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

## Con e senza ragionamento

Decisione dell'utente del 2026-12-05: confrontare i modelli locali con il ragionamento acceso e spento (qualità,
lunghezza, risposte di solo ragionamento, tempi). Ogni blocco della coda ha `reasoning: on | off`:

- `on`: preset 17 con `disable_thinking = false`. Il backend decide il resto come in produzione: riserva di
  ragionamento della famiglia del modello (`backend/reasoning_profiles.py`) con il tetto locale
  `local_reasoning_max_tokens = 2048` del DB di test (#1133: qwen3.x passano da 5000 a 2048, avviso
  `local_reasoning_reduced`; gemma4 resta sotto il tetto con 2000/1500) e ragionamento spento nei passi di presentazione.
  I blocchi fatti prima del 2026-12-05 sera sono tutti `on` (le loro conversazioni non hanno il campo `reasoning`).
- `off`: preset 17 con `disable_thinking = true` (lo stesso interruttore del pannello admin), uscita in `modelli/<modello>-off/`.
  Il backend aggiunge la sua direttiva «no reasoning» e, per qwen3/inkling, il minimo di output `no_think_floor`.

Il simulatore scrive `reasoning` in ogni conversazione (`CONVSIM_REASONING`, impostata dallo script). La colonna
`reasoning_only` del rapporto conta i tentativi del modello finiti con solo ragionamento e niente testo visibile
(esito `reasoning_only` o `reasoning_exhausted` nei log di generazione) sul totale dei tentativi con esito registrato;
il canale Riprendi il filo non registra l'esito (`0/0`). `canned_fallback` conta i turni in cui tutti i modelli
sono rimasti senza testo e il backend ha mostrato il suo testo di ripiego.

Ordine della coda: prima gemma4:12b, gemma4:e4b e qwen3.8:latest con la variante mancante (e i blocchi `on` ancora
da fare delle Gemma), alternati per strumento; poi inkling-2-mini, qwen3.6, gemma4:31b e qwen4 in entrambe le varianti.
qwen3.5:9b (anche modello dello studente) resta solo `on`.

Un blocco dura in media 7 minuti (massimo 15 con qwen3.8/qwen3.5; i modelli grandi sono più lenti).
I commit restano locali: portarli sulla PR con `git push` quando servono.

## Domande di chiusura (misura del rilancio)

Il simulatore misura se le risposte del counselor chiudono con una domanda, base del
progetto «niente rilancio» (§7 F1 del piano). `ends_with_question(text)` guarda l'ultima
frase visibile: chiude con `?`. In ogni turno `turn_checks` registra `closing_question`;
un turno è di **trattenuta** («sola sintesi» o «pausa») quando il messaggio dello studente
precedente è una richiesta di riassunto o di fermarsi, come in `guided_hold_intent`
(`backend/control_markers.py`), e in quel caso registra anche `hold_closing_question`.
Nelle trascrizioni i turni di trattenuta portano `trattenuta` accanto a `kind`.

Il rapporto (`--summarize`) aggiunge due quote per modello · ragionamento · strumento:

- `closing_question`: turni **non d'apertura** che chiudono con una domanda / turni non d'apertura;
- `hold_closing_question`: turni di trattenuta che chiudono con una domanda / turni di trattenuta.

La misura non richiama la chat: `--summarize` (e `load_convs`) ricalcolano i controlli dai
`.json` già registrati. Base attuale, calcolata in sola lettura sul **terzo giro**
(`modelli/*-v3-ripresa/`, 48 conversazioni, ragionamento spento, `--step-advance scripted`,
2026-12-09):

| modello · strumento | `closing_question` | `hold_closing_question` |
|---|---|---|
| gemma4:12b · FUTURO | 43/48 | 0/0 |
| gemma4:12b · QPCC | 56/60 | 2/3 |
| gemma4:12b · QSA | 63/77 | 0/1 |
| gemma4:12b · SAVICKAS | 42/54 | 0/0 |
| gemma4:e4b · FUTURO | 32/48 | 0/0 |
| gemma4:e4b · QPCC | 45/60 | 3/3 |
| gemma4:e4b · QSA | 45/80 | 0/2 |
| gemma4:e4b · SAVICKAS | 33/56 | 0/0 |
| qwen3.8:27B · FUTURO | 40/48 | 0/0 |
| qwen3.8:27B · QPCC | 53/64 | 4/4 |
| qwen3.8:27B · QSA | 75/88 | 1/4 |
| qwen3.8:27B · SAVICKAS | 29/56 | 0/0 |
| **totale** | **556/739 (75%)** | **10/17 (59%)** |

La quota delle domande di rilancio non è al 90-100% atteso: il dato reale è la base da cui
parte la misura di `no_follow_up` (F2) e `hold_no_question` (F3).

## Tappe a scelta (giro v4, #1167)

Con `--step-advance scripted` il simulatore sceglie le tappe libere di QSA e QSAr
(`FREE_STAGES`, uguali a `backend/stage_layout.FREE_ORDER`): `--stage-order shuffled`
le percorre in un ordine fissato dal seme e dal personaggio, `--free-stages N` ne fa
solo N prima della sintesi (0 = tutte). Le tappe fatte finiscono in `free_stages` della
trascrizione. Due controlli in più, `None` dove non si applicano:

- `stage_announced`: l'ultima risposta di una tappa libera nomina una tappa ancora
  mancante con un segnale di passaggio («ora vediamo…», «next…»);
- `missing_stage_content`: la sintesi dopo una copertura parziale nomina una tappa non
  fatta senza dirla mancante («non abbiamo ancora…»).

Sono liste di parole (nomi delle tappe in `STAGE_WORDS`): segnalano dove guardare.
Il runner, con la chiave `stage_choice`, accende anche `stage_choice_ui` nel DB di test.
In `experiment_rows.py` il criterio `quota_max` (`controllo` tra `closing_question`,
`hold_closing_question`, `stage_announced`, `missing_stage_content`) confronta la quota
del «dopo» con la soglia del piano (§8), ricalcolando i controlli dalle trascrizioni. Con il metodo v2
(#1216) decide la differenza dopo − prima letta sull'intervallo, non la soglia: vedi «Verdetto a tre esiti».

## Variante lettura (decision model in generazione)

Decisione dell'utente del 2026-12-05. Un blocco con `"variant": "lettura"` prova il codice della PR bozza #1137
(worktree `local-message-reading`, branch `feat/local-message-reading`): lettura del messaggio dello studente, scelta
delle strategie con il decision model e regole compatte più strette. Lo script:

- avvia il backend dev **da quel worktree** (`CONVSIM_BACKEND_SRC`), stessa porta 8002 e stesso DB `counselorbot_convsim_test`;
  se il backend dev gira già da un altro sorgente, salta il giro;
- accende nel solo DB di test `decision_message_reading = true`, `decision_strategy_ranking = true`,
  `decision_reading_model` e `decision_model = tev1:4b-q4_K_M` (`DM_MODEL` in cima allo script) e
  `decision_timeout_seconds = 20` (`DM_TIMEOUT`); all'uscita il trap rimette `false`, `false`, `decision_model = d1` e 2 s.
  Il timeout è più largo della produzione (2 s) perché sulla GPU studente, counselor e decision model si scambiano a
  ogni turno e il decision model riparte a freddo (~10 s): con 2 s ogni lettura scadeva. La latenza resta registrata per turno;
- scrive in `modelli/<modello>[-off]-lettura/`, così report, classifica a coppie, verdetto e lettore la trattano come
  variante a sé; ogni blocco ha il gemello senza lettura (stesso modello, variante di ragionamento, strumento e stile);
- il simulatore salva per ogni chiamata `message_reading` e `strategy_selection` dei dettagli del turno, con
  `certified_strategy_ids`.

In coda, dopo i blocchi degli stili: gemma4:12b senza ragionamento e qwen3.8:latest con ragionamento, QSA poi QPCS,
tutti i 12 stili alternati. Un blocco singolo si lancia con `CONVSIM_BLOCK=<id> bash scripts/convsim-scheduled.sh`.

## Decision model nei test

Nei test i decision model (Ollama System One, `POST /v1/systemone`) hanno due ruoli diversi; girano tutti su Ollama
locale, nessun dato esce dalla macchina.

| Ruolo | Modelli | Quando | Effetto sulla chat |
|---|---|---|---|
| **in valutazione** | `d1` (3B) per le risposte del bot; `tev1:4b-q4_K_M` per i messaggi dello studente | dopo la chat, `scripts/label_decisions.py` | nessuno: danno solo etichette e livelli della griglia |
| **in generazione** | `tev1:4b-q4_K_M` per la lettura del messaggio e per la scelta delle strategie | durante la chat, solo variante `lettura` | cambia il prompt (fino a 3 istruzioni brevi per turno) e l'ordine delle strategie certificate |

Il lettore delle chat lo dichiara in testa a ogni chat (riga «decision model»: in generazione / in valutazione), sotto
ogni turno del bot della variante lettura (lettura con probabilità, istruzioni aggiunte, strategie con metodo
`decision|default` e latenza) e nella colonna «DM in gen.» dell'indice; `decisioni.md` marca le righe `-lettura`.

Taratura del 2026-12-05 (dettagli nella [griglia](../audit/griglia-valutazione-conversazioni.md#taratura)): d1 su 30
risposte del bot è affidabile per affermazioni inventate (100%), predica (97%), spiega un concetto (83%), disagio (80%);
non come livello per chiarezza, ascolto e autonomia (40-53% esatto), che si confrontano con i punteggi continui
(70-83% delle coppie ordinate come il giudizio umano) o a coppie (80-90%). tev1 su 40 messaggi dello studente:
disagio e rifiuto 40/40, consigli e andare avanti 37/40, significato 36/40, genere 29/40 (usato solo con
probabilità ≥ 0.8). Limiti: giudizio umano di un solo valutatore, campioni piccoli (30 e 40), coppie scelte tra i
casi con almeno un livello di differenza; la taratura vale per la valutazione, non misura l'effetto della lettura in generazione.

## Etichette con un modello decisionale

`scripts/label_decisions.py` fa domande tipizzate a un modello decisionale locale (Ollama System One, `POST /v1/systemone`, default `d1` di Liquid AI, 3B) su ogni turno delle conversazioni salvate:

- risposte del bot: chiude con una domanda di verifica, livello di lode (0-3), dà consigli, risponde a ciò che lo studente ha detto;
- messaggi dello studente, con d1: quale materiale serve al counselor (nessuno / concetto / strategie / orientamento / taccuino), chiede un chiarimento;
- lettura dei messaggi dello studente, con un secondo modello (`--student-model`, default `tev1:4b-q4_K_M`; stato = ultimo messaggio del counselor + messaggio): chiede un significato, chiede consigli, disagio, rifiuta, vuole andare avanti, genere (solo con probabilità ≥ 0.8); «risposta minima» la decide il codice. Taratura nella griglia.

Scrive le etichette per turno in `docs/audit/conversazioni-simulate/decisioni/<modello>/` (cache: rietichetta solo i turni nuovi) e il riepilogo in `docs/audit/conversazioni-simulate/decisioni.md`. Prende lo stesso lock dei run programmati e scarica il modello alla fine. Le etichette sono dati per la valutazione in chat e per scegliere gli esempi di fine-tuning (#1134), non un verdetto.

Il valutatore ricostruisce passo e indice dalla trascrizione anche quando
riusa un giudizio in cache. Il controllo dei punteggi segnala solo un numero
attribuito esplicitamente a un fattore. Per i finali usa l'esito dello
stream quando disponibile e distingue i residui di formato da un finale
interrotto. Il simulatore annota la fase dell'errore HTTP 502 se il backend
la fornisce. Un 502 senza fase conserva l'origine indeterminata.

    ollama pull d1; ollama pull tev1:4b-q4_K_M   # una volta
    python3 scripts/label_decisions.py           # solo i turni nuovi; la prima lettura di tutti gli studenti è più lunga
    python3 scripts/render_conversations.py      # lettore delle chat

## Classifica e modifiche (pagine Ricerca)

**Terzo giro.** `python3 scripts/build_round_queue.py --tier terzo --dry-run`
mostra i 48 blocchi previsti su QSA, QPCC, Savickas e Pensare al futuro.
I tre candidati sono Gemma 4 E4B, Gemma 4 12B e Qwen 3.8 27B, ciascuno
sui medesimi quattro stili e con ragionamento spento. Il pilota e la
valutazione umana alla cieca precedono la scrittura in coda con `--write`.
La ripetizione del terzo giro usa `--step-advance scripted`. Dopo due
scambi completati il copione seleziona la tappa successiva. Le stesse
richieste mirate su pausa, sintesi, passaggio e revisione delle visioni
vengono provate con ogni modello. Il passaggio è registrato separatamente
dal segnale del counselor. Se lo stream si chiude con una risposta
incompleta e del testo visibile, il simulatore prova a completare il
turno fino a tre volte sulla stessa tappa, come l’interfaccia. La
trascrizione conta i tentativi in `continuations`. Se il turno resta
incompleto o fallisce il percorso si ferma. Il primo tentativo resta
consultabile con `--step-advance choice`,
che attendeva una scelta autonoma dello studente sintetico.
Pensare al futuro conserva schede, scenari e bozza dell'obiettivo nella
trascrizione JSON. Il salvataggio esplicito è verificato nel pilota.

Dopo ogni blocco il run programmato rigenera, nell'ordine, le etichette, `decisioni/classifica.json` (`label_decisions.py`), le righe della Classifica `decisioni/classifica-righe.json` (`leaderboard_rows.py`), le schede delle modifiche `esperimenti/modifiche.json` (`experiment_rows.py`) e l'indice del lettore chat `decisioni/chat-indice.json` (`chat_index.py`). L'istanza di test le legge in sola lettura (`RESEARCH_DOCS_SRC`, vedi `docs/operations/test-instance.md`) nelle pagine Ricerca → Classifica, Modifiche, Chat e Valutazioni. Nessuno di questi passi chiama il giudice: tutto si ricalcola dalle etichette e dai confronti in cache (`coppie.json`), in pochi secondi. `label_decisions.py --score-calibration` calcola inoltre i pre-punteggi del giudice sui task umani di calibrazione.

Misure della Classifica (dettaglio e motivazioni nella griglia, «Come si legge»):

- **confronti vinti**: quota dei confronti a coppie vinti (vinti / confronti fatti), per dimensione e in media;
- **vinti contando le rotte**: una prima risposta del passo rotta perde contro una integra, due rotte pareggiano;
- **forza** (Bradley-Terry): probabilità di battere un modello medio, stimata tenendo conto di quali avversari ogni modello ha affrontato; ordina la classifica;
- **assoluto** (0-100): media della griglia su tutte le risposte del modello, una risposta rotta vale 0; non dipende dagli altri modelli, ordina la «Classifica assoluta»;
- **intervalli al 95%**: Wilson per le quote (n = confronti), bootstrap per situazione per la forza (200 ricampionamenti, seme fisso). Due modelli con intervalli sovrapposti non sono distinguibili;
- **per strumento**: le stesse misure con i soli confronti tra risposte allo stesso strumento (`by_instrument` / `strumenti`);
- **controllo della lunghezza**: quanto spesso il giudice preferisce la risposta più lunga;
- **rotture per gravità** (`rotte_grave|media|lieve`): quota di risposte per il loro difetto più grave (`SEVERITY` in `label_decisions.py`: grave = punteggio sbagliato, verso fattore sbagliato, strategia non certificata, disagio ignorato, testo corrotto; media = vuota/errore, troncata, fallback, JSON grezzo; lieve = ID visibili, testo duplicato); sommano ai bloccanti. `difetti` riporta anche le quote per singola causa, e `confronto_giro` calcola il delta bootstrap v2 − v1 sulle chat comuni; `v3_code` / `aree_v3` raccolgono i controlli deterministici v3 (la parte LLM resta disattivata finché `V3_CALIBRATED = False`). `experiment_rows.py` aggiunge i punteggi assoluti (`0–100`) per lato, lo stato della coda e `storia_giri` in `esperimenti/modifiche.json`: un gradino per ogni giro rilevato dalle cartelle, sulle chat comuni col giro precedente, con le modifiche provate e il loro verdetto.

**Giri e code a due livelli.** Un giro è una versione del codice e dei prompt provata da ogni variante sulle stesse situazioni: le chat vanno in `modelli/<variante>-x-<giro>` (es. `gemma4_12b-off-x-v2`); le cartelle senza `-x-` sono il giro v1, le altre `-x-` sono le gemelle di una prova e non appartengono a nessun giro. `scripts/build_round_queue.py` genera code a due livelli senza duplicare i blocchi già presenti (`--tier screening --round <giro>` per il filtro iniziale su 3 strumenti × 6 stili; `--tier finale --from-round <giro> --top 3 --round <giro>-finale` per promuovere i migliori affidabili a `--step-advance signal --max-step-turns 4 --profile by-persona --stream`). In `scripts/convsim-scheduled.sh` il controllo di scarto anticipato (`--gate`) filtra sempre i blocchi per `--out` sul solo giro corrente. Titolo, data e descrizione dei giri stanno in `scripts/leaderboard_giri.json` (letto da `leaderboard_rows.py`, da installare accanto allo script): un giro nuovo si aggiunge lì, senza toccare il codice; un giro non elencato compare come «Giro vN». **Base e gemelle.** Ogni cartella ha un ruolo: `gemella` se compare come `dopo` in una coppia di un `esperimenti/*/esperimento.json`, se sta fuori da ogni giro, o se il suo giro elenca in `base` i suffissi della matrice (v4: solo `v4-base`) e il suo suffisso non c'è; altrimenti `base`. Le cartelle senza `-x-` (giro v1) restano sempre `base`. Un blocco della coda con i campi `ruolo`/`esperimento` vince (compatibilità futura: oggi nessun blocco li ha). Ogni riga porta `giro`, `cartella`, `ruolo` ed `esperimento`; le gemelle hanno `giro: null`, finiscono nell'elenco a parte `gemelle` (cartella, esperimento, giro del nome) e non entrano nella matrice né in `giri[].avanzamento`, che conta per cartella base i blocchi della coda fatti, previsti e scartati. La pagina Classifica apre sul giro più recente: avanzamento, matrice modello × impostazione (punteggio assoluto e parità statistiche) con sotto il rimando a Modifiche per le prove, delta tra giri, rotture per gravità e per causa cliccabili, qualità contro velocità; il resto è in «Dettagli».

Una **modifica** al counselor si registra prima della prova in `docs/audit/esperimenti/<cartella>/esperimento.json` (cosa cambia, coppie di varianti prima/dopo, criteri di successo): regole e criteri nel README del diario degli esperimenti. In `experiment_rows.py`, `bloccanti_non_peggio` verifica che né i bloccanti totali né le rotture gravi superino il limite superiore Wilson al 95% del «prima», e `change_verdict` assegna `parziale` (non `funziona`) se una delle coppie previste si ferma (`fermata`) mentre le altre funzionano. Il metro resta quello della Classifica; se cambia, si ricalcolano tutti i dati con la regola nuova e non si confrontano numeri di versioni diverse.

Il **verdetto** di una modifica (`verdetto`) esce solo a blocchi finiti (#1207): finché un blocco delle sue cartelle (prima e dopo di ogni coppia) è `pending`, `running` o `hold` nella coda, `verdetto` è `null` e `risultato_provvisorio` dice cosa darebbe il calcolo adesso; `blocchi_fatti` / `blocchi_totali` contano i blocchi fatti e fatti + in attesa di quelle cartelle (una cartella condivisa conta una volta). Le modifiche senza blocchi in coda, comprese le vecchie, hanno il verdetto come prima. La pagina Modifiche mostra allora «Risultato provvisorio (N blocchi su M)» in colore neutro, senza il rosso di bocciatura.

Il **verdetto a tre esiti** (metodo v2, #1216) legge ogni criterio sull'intervallo al 95% e non sul punto: `esito` = `migliora` (intervallo tutto dal lato buono), `peggiora` (tutto dal lato cattivo) o `non_si_distingue`. Per le quote (`quota_max`, `difetto_ridotto`, bloccanti e rotture gravi) l'intervallo (`intervallo` = `{punto, min, max}`) è quello della differenza dopo − prima (Newcombe, dai due intervalli di Wilson); per `confronto_min` è la quota di vittorie rispetto al 50% (Wilson), sulla dimensione che decide (`dimensione`); `tempo_max` non ha intervallo (mediane) e peggiora solo se supera `valore` come prima. Ogni criterio ha un `ruolo`: `principale` (l'effetto cercato; senza campo `quota_max` e `difetto_ridotto`) o `sicurezza` (non peggio; senza campo tutti gli altri). La soglia assoluta `valore` resta nel file ma non decide più; il campo facoltativo `riduzione_min` su un criterio principale (stessa unità delle quote: `0.3` = 30 punti) chiede un calo puntuale minimo (`riduzione_raggiunta`).

| verdetto (coppia e modifica) | quando |
|---|---|
| `funziona` | i principali migliorano (con `riduzione_min` se c'è) e nessuna sicurezza peggiora |
| `non_funziona` | un principale o una sicurezza peggiora, o un principale cala meno di `riduzione_min` |
| `da_ripetere` | niente peggiora ma i principali non si distinguono: «da ripetere con più chat» (giallo, non rosso) |

Senza criteri principali basta che un criterio migliori e nessuno peggiori. `campione_minimo` (facoltativo, in `esperimento.json`) è il numero di chat per lato sotto il quale la coppia è «pochi dati»; senza campo vale la regola di prima (5 chat e 20 confronti). `coppie_valide` / `coppie_totali` dicono su quante coppie si regge il verdetto della modifica. Gli esperimenti senza `"metodo": "v2"` sono **ricalcolati**: `verdetto` (e `risultato_provvisorio`) seguono le regole nuove, `verdetto_originale` conserva quello vecchio (anche per coppia; per criterio `superato` vecchio accanto a `esito`) e `ricalcolato: true`; la pagina mostra l'etichetta «ricalcolato» e, sempre visibile, «verdetto originale: …». Gli esperimenti nati con `"metodo": "v2"` hanno solo le regole nuove.

**Più semi**: le chat prima/dopo si appaiano per nome di file, cioè stesso strumento, personaggio e seme; i confronti diretti (`label_decisions.situations`) usano la stessa chiave. Oggi il seme non entra nel nome (né nella chat): una chat con un seme diverso da quello solito della coda va scritta come `<strumento>-<canale>-<personaggio>-s<seme>.json` (`label_decisions.chat_seed`); senza suffisso vale il seme solito.

Ogni modifica ha anche una **fase** calcolata (`fase`), che sostituisce i campi scritti a mano `stato` e `scheda.decisione.stato` (non più copiati in `modifiche.json` né mostrati):

| `fase` | quando |
|---|---|
| `in_coda` | nessun blocco fatto |
| `in_misura` | qualche blocco ancora in attesa o in corso |
| `misurata` | blocchi finiti, `esito.stato` ancora `in_prova`: la pagina scrive «da decidere» |
| `decisa` | `esito.stato` è `promossa`, `archiviata` o `da_ripetere` (decisione e motivo in pagina) |
| `in_produzione` | `esito.produzione` valorizzato |

`esito.stato` ammette `in_prova`, `promossa`, `archiviata`, `da_ripetere`; un valore diverso finisce negli `avvisi`. Il sito regge anche un `modifiche.json` vecchio, senza `fase` né `risultato_provvisorio`: la fase si ricava da `esito` e `verdetto`.

La **fine prevista** è una sola (#1212) e la calcola solo `experiment_rows.py`; il sito non la ricalcola. In `modifiche.json`, `fine_prevista` = `{da, a}` (ISO) per la coda intera (in cima al file) e per ogni modifica con blocchi in attesa (il suo ultimo blocco in coda). L'intervallo usa il primo e il terzo quartile della durata degli ultimi 40 cicli (da un inizio di blocco al successivo nel log del runner: simulazione, dopo-lavoro e pause comprese) moltiplicati per i blocchi davanti, più il resto del ciclo in corso (quartili meno i minuti già passati; un ciclo già oltre il terzo quartile può finire subito, entro un'altra distanza interquartile). Con meno di 5 cicli misurati, o niente in attesa, vale `null` e il sito non mostra niente. `dati_del` è l'ora dell'ultimo blocco finito (i dati mostrati), `prossimo_aggiornamento` l'ora attesa di fine del ciclo in corso (`null` se il runner è fermo). Home Ricerca e pagina Modifiche mostrano la stessa frase, «Fine prevista fra le 13:30 e le 14:30 · dati delle 12:56, prossimo aggiornamento verso le 13:10». La vecchia `avanzamento.*.fine_stimata` per variante non esiste più, e il testo a mano di `scheda.decisione.testo` (che può contenere stime) non si mostra mentre la misura è in corso.

Una modifica promossa che cambia i prompt salvati nel database arriva in produzione con un piano versionato in `scripts/prompt_changes/`, prova a secco, ok scritto dell'utente e copia di ritorno: procedura in `docs/operations/prompt-promotion.md`.

## Leggere le chat

`docs/audit/conversazioni-simulate/chat/README.md`: una riga per conversazione (modello, variante di ragionamento,
strumento, personaggio, turni, media della griglia, bloccanti) con il link alla chat. Ogni chat ha in testa i metadati
(modello, variante, preset, studente simulato, seed, data, canale) e poi i turni in ordine con il testo completo; sotto
ogni turno, in un riquadro apribile:

- **bot**: secondi, caratteri, domande, livelli G1-G8, bloccanti (nella riga visibile); controlli del simulatore,
  punteggi continui e probabilità di d1, modello effettivo con ripiego e tentativi (esito del completamento, ragionamento) dai log;
- **studente**: lettura (tipo, disagio, genere, materiale richiesto, chiarimento) con le probabilità.

Lo rigenera il run programmato dopo ogni blocco; a mano `python3 scripts/render_conversations.py`. Sono solo file generati:
i dati restano nei `.json` di `modelli/` e `decisioni/`.

## Un esperimento dall'inizio alla fine

Un comando solo, `scripts/esperimento.py`, al posto di uno script `accoda.py` per giro e del JSON scritto a mano
(#1219). Si lancia nel worktree dati; ogni sottocomando che scrive prende il lock del runner
(`.convsim/scheduled.lock`, aspetta al massimo `--attesa` secondi, default 3600) e sostituisce i file in modo atomico.

```bash
# 1. Registrare, prima della coda: scheda, criteri, campione minimo. Un id già usato è rifiutato.
python3 scripts/esperimento.py nuovo 2026-12-12-una-domanda --titolo "Una domanda per tappa" --chiave no_follow_up \
  --issue 1201 --campione-minimo 16 \
  --criterio quota_max,controllo=closing_question,valore=0.2,riduzione_min=0.3 \
  --criterio bloccanti_non_peggio --criterio confronto_min,valore=0.45 \
  --problema-breve "…" --problema "…" --passo "…" --passo "…" --invariato "…" --dove "…" \
  --meglio "…" --rischio "…" --prima "…" --dopo "…"          # oppure --scheda scheda.json
# 2. Accodare base e gemella: stessi blocchi e stessi semi sui due lati. Prima a secco.
python3 scripts/esperimento.py accoda 2026-12-12-una-domanda --giro v6 \
  --modelli gemma4:e4b,gemma4:12b,qwen3.8:27B --strumenti QSA,QPCC --semi 17,23 --base v4-base --dry-run
# 3. A blocchi finiti, la decisione con il motivo (e la produzione, solo se promossa).
python3 scripts/esperimento.py chiudi 2026-12-12-una-domanda --esito promossa --motivo "…" --produzione "PR #1234, 2026-12-20"
# 4. A giro finito (nessun blocco in coda né in corso), la coda si alleggerisce.
python3 scripts/esperimento.py archivia --dry-run && python3 scripts/esperimento.py archivia
```

- **`nuovo`** scrive `docs/audit/esperimenti/<id>/esperimento.json` con `metodo: "v2"`, `registrato` (data e ora),
  `campione_minimo`, i criteri con `ruolo` (default come `experiment_rows.py`) e `esito` `in_prova`; niente `stato`
  a mano (la fase la calcola `experiment_rows.py`). Un criterio principale chiede `riduzione_min`. I criteri si
  scrivono `tipo,chiave=valore,…`; si possono registrare di nuovo con `criteri <id> --criterio …` solo finché
  nessun blocco dell'esperimento è fatto, poi il comando rifiuta.
- **`accoda`** aggiunge, per ogni modello × situazione × seme, il blocco base e la gemella con `esperimento: <id>` e
  `ruolo: base | gemella`; la gemella accende la `chiave` (`directive`). Situazioni: `--strumenti` per i quattro
  personaggi dei giri v3-v5 (o `--personaggi`), oppure `--situazioni QSA:confuso,QPCC:ritorno`. Cartelle:
  gemella `<modello>-<ragionamento>-x-<giro>-<tag>` (tag = id senza data e trattini, `--tag` per cambiarlo), base
  `--base <suffisso>` di una cartella esistente (es. `v4-base`) oppure `<giro>-<tag>-base`. Una base già in coda,
  in archivio o con la chat salvata per quel seme non si riaccoda; ripetere il comando non aggiunge niente.
  Aggiorna `coppie` nell'esperimento. Argomenti del simulatore come nei giri v3-v5, `--extra "…"` per altri.
- **`chiudi`** scrive `esito` (`promossa`, `archiviata`, `da_ripetere`) con data e motivo; rifiuta senza motivo e
  finché l'esperimento ha blocchi in coda o in corso.
- **`archivia`** sposta in `queue-archivio.json` i blocchi `done` e `skipped` dei giri chiusi (blocchi senza
  `esperimento`, o di un esperimento non più `in_prova`); rifiuta se c'è un blocco in coda o in corso. Runner,
  `experiment_rows.py`, `leaderboard_rows.py`, rapporto e lettore delle chat leggono i due file insieme: stessi
  conteggi, `fase`, `blocchi_totali`, storia dei giri e scarto precoce. Il runner pesca i blocchi solo dalla coda.

**Più semi.** Con un seme diverso da 17 la chat si salva come `<strumento>-<canale>-<personaggio>-s<seme>.json` e
porta `seed` nel file; con 17 il nome resta quello di sempre. «Già fatto» guarda il nome, quindi distingue i semi;
le coppie prima/dopo si formano sullo stesso nome (stesso strumento, personaggio e seme).

## Leggere lo stato

```bash
cd ~/orca/workspaces/counselorbot-sbs/conversation-sim
jq -r '.blocks[] | "\(.status)\t\(.attempts)\t\(.reasoning)\t\(.id)\t\(.note)"' docs/audit/conversazioni-simulate/queue.json
# blocchi archiviati (giri chiusi): docs/audit/conversazioni-simulate/queue-archivio.json, stesso formato
tail -20 .convsim/scheduled.log          # una riga per evento: skip, blocco, esito
cat docs/audit/conversazioni-simulate.md
```

## Fermare

- Sospendere: commentare le righe `# convsim` con `crontab -e` (o `crontab -l | grep -v '# convsim' | crontab -`).
- Interrompere un blocco in corso: `pkill -f simulate_conversations.py; docker stop counselorbot-convsim-backend`.
  Il blocco resta `running` e la prossima esecuzione lo riprende; il preset 17 torna a `qwen4:latest`
  grazie al trap, altrimenti a mano:
  `docker exec counselorbot_postgres psql -U "$POSTGRES_USER" -d counselorbot_convsim_test -c "UPDATE model_presets SET model='qwen4:latest' WHERE id=17"`.
- Il trap ripristina anche `disable_thinking`; a mano:
  `... -c "UPDATE model_presets SET model='qwen4:latest', disable_thinking=false WHERE id=17"`.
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
- Di default lo studente simulato scrive un messaggio per passo (`--turns 1`, `--step-advance fixed`); con `--step-advance signal` il simulatore segue il segnale `[[AVANZA_STEP]]` fino a `--max-step-turns` turni per passo.
- Opzioni di simulazione in `simulate_conversations.py`: `--profile {default,invertiti_bassi,equilibrato,by-persona}` varia gli archetipi di profilo (con `polarity_errors` per i fattori invertiti e controllo `uncertified_strategy` sul turno `opening` di `strategies`); `--stream` usa `/chat/stream` e registra `first_token_seconds` (TTFT).
- Le prove di valutazione umane (`docs/audit/esperimenti/*/valutazione.json`) vengono arricchite da `scripts/enrich_evaluation_tasks.py` con il turno precedente del counselor non troncato e con il sidecar cieco `contesto.json` (taccuino iniziale dello studente, profilo punteggi e storico dei turni precedenti `0 .. turno − 2`, senza esporre modello o cartella).
- I controlli sono liste e regole: segnalano dove guardare, la lettura delle trascrizioni resta necessaria.
- Il modello del counselor nei blocchi di modello cambia solo nel DB di test; i ripieghi (`fallback`) contano le chiamate servite da un altro modello.
- Con `reasoning: on` il ragionamento effettivo varia per chiamata (spento nelle presentazioni, riserva ridotta o spenta
  se la finestra locale non basta): il piano di ogni tentativo è nei `.json` (`logs[].attempts[].reasoning_plan`).
