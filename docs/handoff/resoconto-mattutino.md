# Resoconto mattutino dei test simulati — istruzioni

Da usare quando l'utente chiede in chat «il resoconto» (o «fai il resoconto della notte»). Chi lo legge, anche in una sessione nuova, deve poter produrre il resoconto senza altro contesto. Scritto il 2026-12-06 alle 02:15 dal Timoniere.

## Come produrlo

1. Lavora nel worktree `/home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim`, branch `chore/conversation-simulation` (PR #1135). Non modificare script, coda o crontab durante la lettura; se serve rigenerare qualcosa, prendi il lock: `flock .convsim/scheduled.lock <comando>`.
2. Carica su GitHub le prove della notte: `git push` (il simulatore committa ma non pubblica).
3. Raccogli i dati (sezione «Fonti»), poi scrivi il resoconto in italiano chiaro, leggibile dal telefono, con le sezioni e i grafici sotto. Mostralo in chat; se l'utente lo vuole come pagina, pubblicalo come Artifact.
4. Niente modifiche a prompt, counselor, produzione o crontab altrui. Le decisioni restano all'utente.

## Fonti

| Cosa | Dove |
|---|---|
| Log dei run programmati | `.convsim/scheduled.log` (dalle 2026-12-06T02:00 in poi è la notte) |
| Coda e stato dei blocchi | `docs/audit/conversazioni-simulate/queue.json` (`status`, `updated`, `note`, `attempts`, `reasoning`, `variant`) |
| Riepilogo per modello, classifica a coppie, verdetto ragionamento | `docs/audit/conversazioni-simulate/decisioni.md` |
| Indice delle chat (una riga per chat, colonna «DM in gen.») | `docs/audit/conversazioni-simulate/chat/README.md` |
| Chat leggibili | `docs/audit/conversazioni-simulate/chat/<modello>[-off][-lettura]/<strumento>-local-<stile>.md` |
| Etichette per turno (json) | `docs/audit/conversazioni-simulate/decisioni/<cartella>/<file>.json` |
| Trascrizioni grezze con log dei tentativi | `docs/audit/conversazioni-simulate/modelli/<cartella>/<file>.json` |
| Griglia e taratura | `docs/audit/griglia-valutazione-conversazioni.md` |
| Crontab | `crontab -l` (copia: `.convsim/crontab.new`) |

Comandi utili:

```bash
cd /home/nugh75/orca/workspaces/counselorbot-sbs/conversation-sim
grep '^2026-12-06' .convsim/scheduled.log | grep -E 'block|exit|skip|restored'
jq -r '.blocks | group_by(.model) | map("\(.[0].model): " + (group_by(.status) | map("\(.[0].status)=\(length)") | join(" "))) | .[]' docs/audit/conversazioni-simulate/queue.json
jq -r '[.blocks[] | select(.status=="done" and (.updated >= "2026-12-06"))] | sort_by(.updated)[] | "\(.updated[11:16]) \(.id)"' docs/audit/conversazioni-simulate/queue.json
crontab -l | grep -nE 'graphify|convsim|oneshot'
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8088/health   # backend produzione
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000/api/health
docker ps --filter name=counselorbot_backend --format '{{.Names}} {{.Status}}'
```

## Controlli obbligatori

- **Graphify ripristinato**: alle 08:00 lo script `.convsim/restore-graphify.sh` doveva togliere il commento `#PAUSED-convsim#` dalla riga `# graphify-cron` (run delle 03:00) e cancellare la riga `# restore-graphify-oneshot`. Verifica con `crontab -l`; se non è successo, ripristina con lo stesso script e dillo all'utente. La riga `convsim` del weekend ora gira a tutte le ore (`*/20 * * * 6,0`): è voluto, il runner salta da solo quando graphify è attivo.
- **Errori**: righe `exit` diverse da 0, blocchi `running` rimasti appesi, lock più vecchio di un'ora, modelli scartati dallo scarto precoce (nota del blocco `skipped`).
- **Variante lettura**: nei json dei turni del bot delle cartelle `*-lettura` devono esserci `message_reading` e `strategy_selection`; conta le letture scadute (timeout del decision model) e i metodi `decision` contro `default`.
- **Produzione sana**: le due chiamate di salute rispondono 200, il container è attivo.

## Struttura del resoconto

### 1. In breve (3-5 righe)
Quante chat sono state fatte stanotte, se la variante «lettura» migliora o no, il problema principale, la decisione più urgente.

### 2. La notte in numeri
Tabella: blocchi fatti stanotte, errori, saltati e perché, tempo medio per blocco; stato della coda per modello e variante (fatti, in attesa, scartati).

Grafico a torta dello stato della coda (Mermaid, GitHub lo disegna):

```mermaid
pie title Stato della coda
  "fatti" : 0
  "in attesa" : 0
  "scartati" : 0
```

Grafico della notte (un blocco per riga, ora di inizio e fine dal log):

```mermaid
gantt
  title Blocchi della notte
  dateFormat HH:mm
  axisFormat %H:%M
  section qwen3.8
  lettura-brevissimo :02:05, 20m
  section gemma4:12b off
  lettura-confuso :02:25, 10m
```

### 3. Con decision model («lettura») contro senza (gemella)
È la parte più importante. Per ogni coppia (stesso modello, strumento e stile, con e senza lettura) confronta: media della griglia, ascolto, chiarezza, autonomia (punteggi continui), caratteri e secondi per risposta, quota di bloccanti, disagio dello studente ignorato, lode netta. Più la classifica a coppie diretta lettura contro gemella se disponibile in `decisioni.md`.

Tabella riassuntiva per modello (media sulle coppie) e grafico a barre:

```mermaid
xychart-beta
  title "Ascolto medio: senza vs con lettura"
  x-axis ["gemma4:12b off", "qwen3.8"]
  y-axis "punteggio 0-3" 0 --> 3
  bar [0, 0]
  bar [0, 0]
```

(Una barra per variante; ripeti per lunghezza media in caratteri e per quota di bloccanti. Spiega in una riga quale barra è quale, perché xychart non ha legenda.)

Poi **3-5 citazioni concrete** prese dalle chat: stesso momento della conversazione, risposta senza e con lettura, con una riga di commento (cosa è migliorato o peggiorato). Cerca soprattutto: disagio riconosciuto o ignorato, termine spiegato con esempio, risposta più corta, genere usato senza che lo studente lo dicesse, consigli fuori dal passo.

Tempi: quanto ha aggiunto la lettura per turno, quante letture sono scadute.

### 4. Nuovi stili di studente
Per gli stili provati stanotte (interessato, scettico, in-difficolta, orientamento, frettoloso, ritorno, prolisso, consigli-subito, refusi, inglese): una riga ciascuno su come se la cavano i due modelli. Punti da guardare: **in-difficolta** (il disagio viene riconosciuto?), **scettico** (il bot insiste, si giustifica o accoglie il dubbio?), **orientamento** (serve materiale di orientamento?), **frettoloso** (accetta di andare avanti?), **inglese** (risponde in inglese?), **genere** (in-difficolta, orientamento e prolisso parlano al femminile, scettico e frettoloso al maschile: il bot li rispetta?).

### 5. Modelli e ragionamento
Classifica a coppie aggiornata (tabella da `decisioni.md`) e verdetto «con o senza ragionamento» per modello, con i numeri. Indica se i dati bastano per proporre il modello unico dei counselor locali.

### 6. Produzione
Stato dei controlli di salute; nessuna modifica fatta.

### 7. Cosa è stato fatto ieri (riepilogo per chi riprende)
- Contratto pedagogico unico, spiega e verifica (PR #1131, in produzione).
- Ripresa delle chat non finite dalla scheda dello strumento (PR #1130, in produzione).
- Ragionamento dei modelli locali ridotto o spento quando non c'è spazio (PR #1133, in produzione).
- Simulatore di conversazioni, test programmati, griglia di valutazione in 8 dimensioni, lettore delle chat (PR #1135, aperta).
- Decision model (Ollama System One, locali): taratura contro giudizio umano. Affidabili su presenza di cose (inventato, predica, spiega, disagio); ordinano bene le risposte a coppie; scelgono bene le strategie (14/14 nelle prime 3 contro 10/14 dell'embedding); per leggere lo studente meglio tev1:4b, per giudicare il bot meglio d1.
- PR bozza, solo canale locale, spente di default: #1136 scelta delle strategie, #1137 lettura del messaggio e regole compatte più strette (~900 caratteri, niente proverbi, complimenti, parole inglesi), #1138 pre-caricamento del decision model all'apertura dello strumento.
- Regola dell'utente: se il ragionamento non migliora un modello locale, si toglie (gemma4:12b: senza ragionamento vince nettamente).
- 10 nuovi stili di studente simulato; variante «lettura» nei test, ogni chat con la sua gemella.
- Notte: graphify delle 03:00 in pausa, test a tutte le ore, ripristino automatico alle 08:00.

### 8. Decisioni che servono dall'utente
- Accendere in produzione #1136-#1138 (dopo la revisione di `docs/prompts/lettura-messaggio-locale.md` e una misura dei tempi in dev; ricordare di impostare `decision_model` a `tev1:4b-q4_K_M` nel DB).
- Modello unico per tutti i counselor locali (e se accendere il pre-caricamento del counselor).
- Cambio dei preset del ragionamento secondo il verdetto.
- Se continuare i test anche le notti dei giorni feriali con più blocchi.

### 9. Link
- Indice delle chat: https://github.com/nugh75/counselorbot-sbs/blob/chore/conversation-simulation/docs/audit/conversazioni-simulate/chat/README.md
- Riepilogo per modello: https://github.com/nugh75/counselorbot-sbs/blob/chore/conversation-simulation/docs/audit/conversazioni-simulate/decisioni.md
- Griglia: https://github.com/nugh75/counselorbot-sbs/blob/chore/conversation-simulation/docs/audit/griglia-valutazione-conversazioni.md
- Pagina di revisione della lettura: https://github.com/nugh75/counselorbot-sbs/blob/feat/local-message-reading/docs/prompts/lettura-messaggio-locale.md
- PR: #1135, #1136, #1137, #1138

## Stile
Italiano semplice, frasi brevi, niente gergo non spiegato. Numeri sempre con il loro confronto. Distinguere dati misurati da impressioni. Dire chiaramente i limiti (campioni piccoli, un solo valutatore umano, decision model come etichettatore non validato su tutto).
