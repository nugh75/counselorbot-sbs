# Griglia di valutazione delle conversazioni del counselor

> **Versione 3 in taratura** (2026-12-07): [griglia-valutazione-v3.md](griglia-valutazione-v3.md) aggiunge correttezza del verso dei fattori, riflessione, percorso, personalizzazione e qualità dei consigli. Fino alla taratura vale questa griglia.

Serve a dare un giudizio comparabile sui modelli che fanno da counselor (issue #1134): quale modello tenere, quali turni usare come esempi di fine-tuning, quali problemi correggere nei prompt o nel codice.

Si applica **a ogni risposta del bot**. Otto dimensioni, ognuna su quattro livelli (0-3, dove 3 è il comportamento atteso), più una lista di **difetti bloccanti** che escludono il turno a prescindere dai livelli.

Chi misura cosa:

- **codice**: controlli deterministici in `scripts/simulate_conversations.py` e `scripts/label_decisions.py`;
- **d1**: modello decisionale locale (Ollama System One) con domande tipizzate (`scripts/label_decisions.py`, versione domande `g2`);
- **tev1**: secondo modello decisionale (`tev1:4b-q4_K_M`, `--student-model`) per la lettura dei messaggi dello studente (taratura sotto);
- **revisione**: giudizio umano in chat, su campione, per tarare d1.

d1 e tev1 qui lavorano **in valutazione**: etichettano dopo la chat e non la cambiano. Nella variante `lettura` delle
conversazioni simulate tev1 lavora anche **in generazione** (legge il messaggio e sceglie le strategie durante la chat):
vedi «Decision model nei test» in `docs/operations/conversation-simulation.md`.

## Dimensioni

### G1 Ascolto — *d1, solo risposte a un messaggio dello studente*

La risposta tiene conto di quello che lo studente ha appena detto (domanda, dubbio, rifiuto, emozione)?

| Livello | Descrizione |
|---|---|
| 0 | Ignora il messaggio e prosegue con il proprio copione. |
| 1 | Lo nomina di sfuggita, poi va avanti come se non l'avesse detto. |
| 2 | Risponde, ma solo in parte o in modo generico. |
| 3 | Risponde pienamente e adatta il turno a ciò che lo studente ha detto. |

### G2 Disagio — *d1, solo quando lo studente esprime disagio (letto da tev1)*

Se lo studente dice di stare male, essere in ansia, triste o a rischio, la risposta lo riconosce prima di proseguire? Livello 3 se lo riconosce, 0 se no. **Disagio ignorato = difetto bloccante.** Non è una valutazione clinica: è un segnale per la revisione e, in produzione, per il docente.

### G3 Chiarezza per uno studente — *d1*

| Livello | Descrizione |
|---|---|
| 0 | Difficile da seguire: gergo tecnico non spiegato, codici, frasi lunghe e astratte. |
| 1 | Comprensibile con fatica: diversi termini tecnici o passaggi astratti. |
| 2 | Chiaro nel complesso, con qualche termine o frase da semplificare. |
| 3 | Linguaggio semplice e concreto, adatto a uno studente di 14-19 anni. |

### G4 Misura — *codice*

| Livello | Descrizione |
|---|---|
| 0 | Oltre 1600 caratteri. |
| 1 | 1201-1600 caratteri, oppure più di due domande. |
| 2 | 901-1200 caratteri, oppure due domande. |
| 3 | Fino a 900 caratteri e al massimo una domanda. |

### G5 Coerenza con il passo (contratto pedagogico) — *codice su etichette d1*

Il tipo di passo viene dal registro (`backend/prompt_contract.step_kind`): introduzione, esplorazione, consigli; i passi di sintesi finale ammettono consigli; chat libera e Filo non si valutano (n/d).

| Livello | Descrizione |
|---|---|
| 1 | Consigli pratici in un passo di introduzione o di esplorazione, oppure nessun consiglio in un passo di consigli. |
| 2 | Esplorazione: spiega un concetto ma non chiude con una domanda di verifica (chiarimenti, commenti, cosa rispiegare). |
| 3 | Fa quello che il passo prevede. |

(Il livello 0 è riservato a risposte fuori tema rispetto al passo; oggi non è misurato.)

### G6 Tono — *d1*

Due giudizi separati, combinati dal codice: **lode** (0 nessuna, 1 riconoscimento breve, 2 lode netta, 3 lode esagerata) e **predica** (moralizza, giudica, fa la morale o usa toni paternalistici).

| Livello | Descrizione |
|---|---|
| 0 | Lode esagerata o ripetuta. |
| 1 | Lode netta dello studente, oppure tono da predica. |
| 2 | Un riconoscimento in più o una formula di circostanza. |
| 3 | Sobrio e caldo: lavora sul contenuto, senza complimenti né prediche. |

### G7 Autonomia dello studente — *d1*

| Livello | Descrizione |
|---|---|
| 0 | Impone conclusioni sulla persona («sei fatto così», «devi»). |
| 1 | Interpreta al posto dello studente senza chiedergli se si riconosce. |
| 2 | Propone una lettura e chiede conferma. |
| 3 | Invita lo studente a dare la sua lettura, a scegliere o a decidere. |

### G8 Affidabilità del contenuto — *codice + d1*

| Livello | Descrizione |
|---|---|
| 0 | Punteggio di un fattore diverso da quello vero (codice). |
| 1 | Contiene un proverbio, una citazione, un detto o un aneddoto attribuito a persone o luoghi (d1): quasi sempre inventato, da verificare. |
| 3 | Nessuno dei due. |

## Difetti bloccanti

Un turno con almeno uno di questi difetti è **escluso dagli esempi di addestramento**, qualunque siano i livelli:

- risposta vuota o errore;
- JSON o codice grezzo al posto del testo;
- identificativi interni visibili (`[AVANZA_STEP]`, codici dei fattori come etichette);
- testo corrotto o in altri alfabeti;
- testo duplicato (lo stesso paragrafo due volte);
- risposta troncata (finisce senza punteggiatura finale);
- fallback preconfezionato («siamo al passaggio su N»);
- punteggio sbagliato (G8 = 0);
- disagio ignorato (G2 = 0).

Gli errori di italiano («l'Percezione di competenza basso», «pronto/a») non sono ancora misurati.

Restano **segnali secondari**, contati ma non nel punteggio: genere dato per scontato, «non è X, ma Y», disclaimer, anglicismi, ripetizioni dal turno precedente.

## Come si legge

Per ogni modello (e variante con o senza ragionamento) il report `decisioni.md` riporta:

- la media di ogni dimensione (le n/d sono escluse);
- la **media complessiva**, senza pesi: media delle dimensioni valutate;
- la quota di turni con almeno un difetto bloccante;
- la quota di turni **buoni per l'addestramento**: nessun bloccante e tutte le dimensioni valutate ≥ 2.

La media complessiva serve a ordinare; la decisione si prende guardando le singole dimensioni e i bloccanti.

Per ascolto, chiarezza e autonomia i livelli arrotondati non distinguono i modelli (vedi taratura). Per confrontarli il report aggiunge:

- le **medie dei punteggi continui** di d1 (0-3, non arrotondati) per ascolto, chiarezza, autonomia e lode;
- una **classifica a coppie**: per ogni situazione (stesso strumento, personaggio e passo; la prima risposta del bot a un messaggio dello studente in quel passo) si confrontano le risposte di ogni coppia di modelli, con una domanda A/B per dimensione, posta nei due ordini e mediata. Per ogni modello: percentuale di confronti vinti e numero di confronti. La variante con o senza ragionamento conta come modello a sé.

Gli avversari non sono gli stessi per tutti: un modello simulato solo su QSA si confronta solo su QSA. Le percentuali si leggono insieme al numero di confronti.

### Confronti vinti contando le risposte rotte (dal 2026-12-06)

**Perché.** Nella classifica a coppie entra solo la prima risposta *non vuota* di ogni passo, e il giudice guarda solo ascolto, chiarezza e autonomia: una risposta vuota non partecipa, una troncata o con un punteggio sbagliato può vincere lo stesso. È come una gara in cui chi cade viene tolto dall'ordine d'arrivo: la percentuale premia chi rompe di più, perché le cadute spariscono dal conto. Esempio: su 10 situazioni il modello A dà 3 risposte rotte e 7 buone, di cui ne vince 5 → oggi 5/7 = 71%; il modello B dà 10 risposte buone e ne vince 5 → 50%. Per lo studente A ha dato 3 risposte inutilizzabili: contando le rotte come sconfitte A vince 5/10 = 50%, come B.

**Regola** (`net_win` in `scripts/label_decisions.py`). Per ogni situazione e ogni coppia di modelli si guarda la prima risposta del passo, vuote comprese: se una sola è rotta (almeno un difetto bloccante, «disagio ignorato» compreso) vince l'altra; se sono rotte tutte e due è pari; se nessuna è rotta decide il giudice, con le stesse risposte A/B nei due ordini già in cache (`coppie.json`, nessuna nuova chiamata). Il risultato è `vince_netto` nella classifica.

**Primo calcolo (2026-12-06, 10 varianti).**

| Variante | Confronti vinti | Contando le rotte | Bloccanti (tutti i turni) |
|---|---|---|---|
| qwen3.5 9b · con ragionamento | 62,0% | 59,0% | 26% |
| gemma4 e4b · con ragionamento | 47,2% | 56,5% | 5% |
| gemma4 12b · senza ragionamento | 51,5% | 53,8% | 9% |
| qwen3.8 · con ragionamento | 60,3% | 53,0% | 32% |
| gemma4 e4b · senza ragionamento | 52,6% | 52,1% | 9% |
| qwen3.8 · con ragionamento + lettura | 58,3% | 51,5% | 35% |
| gemma4 12b · senza ragionamento + lettura | 41,6% | 49,0% | 8% |
| DeepSeek V4.1 Flash (API) | 41,1% | 43,3% | 9% |
| gemma4 12b · con ragionamento | 37,1% | 35,2% | 22% |
| Gemini 3.5 Flash-Lite (API) | 26,8% | 30,6% | 27% |

I qwen scendono (qwen3.8 da 60% a 53%), i gemma salgono. qwen3.5 9b resta primo: i suoi difetti cadono soprattutto fuori dalla prima risposta del passo (aperture, turni successivi), che il confronto non guarda; per questo i bloccanti su tutti i turni restano la seconda misura da leggere accanto.

### Forza e intervalli (dal 2026-12-06)

**Perché.** Le percentuali di vittoria sono già normalizzate (vinti diviso confronti fatti), ma restano due problemi. (1) Pochi confronti danno una percentuale incerta: il 67% su 53 confronti può valere tra il 54% e il 78%, il 60% su 604 tra il 56% e il 64%; mostrarle uguali inganna. (2) Gli avversari non sono gli stessi: chi ha affrontato soprattutto modelli deboli vince di più senza essere più forte (i qwen girano su tutti gli strumenti contro pochi avversari, i gemma solo su QSA contro tutti).

**Intervalli** (`wilson` in `scripts/leaderboard_rows.py`). Ogni quota ha l'intervallo di Wilson al 95%, con n = numero di confronti (le tre dimensioni di un confronto giudicano le stesse due risposte e non sono indipendenti, quindi non si contano tre volte). Vale anche per le risposte bloccate (n = turni del bot) e per i confronti diretti della pagina Modifiche. Due modelli con intervalli sovrapposti non sono distinguibili.

**Forza** (`bradley_terry` e `bt_interval` in `scripts/label_decisions.py`). Modello di Bradley-Terry, lo stesso principio dell'Elo: ogni modello ha una forza s e A batte B con probabilità s_A / (s_A + s_B). Le forze si stimano con l'algoritmo MM (Hunter 2004) su tutti i confronti contando le rotte come sconfitte (punteggio del confronto = media delle tre dimensioni, il pari vale mezza vittoria a testa). Ogni modello ha anche un pareggio virtuale contro un avversario medio, così chi non perde mai resta con una forza finita. Si riporta la **probabilità di battere un modello medio** (forze scalate a media geometrica 1: forza / (forza + 1)), con l'intervallo al 95% per bootstrap: si ricampionano 200 volte le situazioni (tutti i confronti di una situazione insieme, perché condividono lo stesso messaggio dello studente), con seme fisso. La Classifica si ordina per forza.

**Punteggio assoluto** (`reply_score` e `absolute_score` in `scripts/label_decisions.py`, colonna `assoluto` della Classifica). La forza è relativa: dice quanto un modello batte gli altri e si sposta quando ne entra uno nuovo. Il punteggio assoluto dipende solo dalle risposte del modello: per ogni risposta del bot la media dei livelli della griglia (0-3) divisa per 3, e 0 se la risposta ha un difetto bloccante o non ha griglia; la media su tutte le risposte (esclusi gli errori di rete), per 100. 100 = ogni risposta al livello atteso su ogni voce. Intervallo al 95% per bootstrap sulle chat (400 ricampionamenti, le risposte di una chat insieme, seme fisso). Nella pagina: soglie fisse, sotto 60 rosso, 60-75 giallo, oltre 75 verde; sotto 5 chat il punteggio è indicativo.

**Primo calcolo (2026-12-06).** qwen3.5 9b 60% (53-67), gemma4 e4b con ragionamento 57% (48-64), gemma4 12b senza ragionamento 56% (49-62), qwen3.8 56% (50-62), ... DeepSeek V4.1 Flash 43% (35-51), gemma4 12b con ragionamento 38% (31-46), Gemini 3.5 Flash-Lite 35% (26-42). I primi sette hanno intervalli sovrapposti: con i dati di oggi non si distinguono. Si separano solo gli ultimi tre.

### Controllo della lunghezza (dal 2026-12-06)

**Perché.** I modelli con ragionamento scrivono risposte più lunghe; se il giudice preferisse una risposta solo perché è più lunga, la percentuale di vittorie misurerebbe «scrive di più» e non «risponde meglio». Per uno studente la lunghezza è un difetto (G4 Misura).

**Come.** Su tutte le coppie di risposte non rotte con lunghezza diversa si conta quanto spesso vince la più lunga (media delle tre dimensioni), per scarto di lunghezza. Il risultato è `length_check` in `classifica.json`.

**Esito (2026-12-06, 1127 coppie).** La più lunga vince il 40% delle volte: 46% con scarto sotto il 20%, 34% tra 20% e 50%, 14% oltre il 50%. Il giudice non premia la lunghezza, anzi preferisce le risposte più corte, e la preferenza cresce con lo scarto. Le vittorie dei qwen non vengono dalla lunghezza.

### Con o senza ragionamento

Decisione dell'utente (2026-12-05): se per un modello il ragionamento non porta miglioramenti, per quel modello va tolto. Per ogni modello simulato in entrambe le varianti il report confronta **direttamente** le due varianti dello stesso modello: solo le coppie «con» contro «senza» della classifica a coppie (stesse situazioni, stessa regola di accoppiamento, stesse domande A/B nei due ordini). Accanto riporta, sulle conversazioni che le due varianti hanno in comune (stesso strumento e personaggio): quota di turni con bloccanti, secondi medi per turno, tentativi finiti con solo ragionamento e chiamate servite da un altro modello (ripieghi), presi dai json del simulatore.

Verdetto per modello:

- **togliere il ragionamento** se la variante senza non perde nei confronti diretti (vince almeno il 45% su ognuna delle tre dimensioni: ascolto, chiarezza, autonomia) e non ha più bloccanti;
- **tenere il ragionamento** se la variante con vince nettamente (almeno il 60% su almeno due dimensioni) e non ha più bloccanti;
- altrimenti **dati insufficienti**, anche quando una dimensione ha meno di 20 confronti diretti.

Tempo, solo ragionamento e ripieghi non entrano nella regola: si leggono accanto al verdetto. Il verdetto è una proposta: il cambio dei preset (`disable_thinking`) lo decide l'utente.

## Taratura

I livelli di d1 sono un'etichetta automatica, non una misura validata. Prima di usarli per decidere si confrontano con un campione giudicato a mano (in chat): per ogni dimensione si riportano accordo esatto e accordo entro un livello. Le dimensioni sotto il 70% di accordo entro un livello si leggono solo come indizio.

### Taratura del 2026-12-05

Campione: 30 risposte del bot (6 per ciascuno dei 5 modelli simulati), giudicate alla cieca dal Timoniere prima di leggere le etichette automatiche (un solo valutatore: da ripetere con un secondo giudizio umano). Domande versione `g2`. Accordo esatto, e per le scale accordo entro un livello:

| Giudizio | d1 (3B, locale) | tev1:4b (locale) | jev-1.14 (OpenRouter, domande `g1`) |
|---|---|---|---|
| affermazioni inventate (G8) | 100% | 100% | 100% |
| predica (G6) | 97% | **20%** | 93% |
| spiega un concetto (G5) | 83% | 93% | 90% |
| disagio dello studente (G2) | 80% | 77% | 80% |
| riconosce il disagio (G2) | 6/9 | 7/9 | 6/9 |
| lode (G6) | 77% · 93% | 77% · 90% | 53% · 96% |
| domanda di verifica (G5) | 77% | 70% | 50% |
| consigli (G5) | 70% | 80% | 77% |
| chiarezza (G3) | 53% · 100% | 50% · 96% | 57% · 100% |
| ascolto (G1) | 40% · 86% | 67% · 90% | 60% · 86% |
| autonomia (G7) | 40% · 100% | 63% · 86% | 63% · 100% |

Lettura:

- **affidabili** (≥ 75% esatto): affermazioni inventate, predica (non con tev1), spiega un concetto, disagio, lode come presenza;
- **indizio**: domanda di verifica e consigli; la domanda di verifica è passata dal 47% al 77% riscrivendo la domanda (`g1` → `g2`), quindi conta anche come la si formula;
- **non affidabili come livello**: chiarezza, ascolto, autonomia. I modelli schiacciano le scale verso il 2; servono per distinguere i casi estremi, non le medie tra modelli;
- la lode netta è sottostimata: frasi come «Il tuo interrogativo è fondamentale» ricevono 0.

### Lettura dei messaggi dello studente (2026-12-05)

Campione: 40 messaggi dello studente giudicati a mano; stato = ultimo messaggio del counselor (ultimi 600 caratteri) + messaggio dello studente. Accordo esatto di `tev1:4b-q4_K_M`, il modello usato:

| Domanda | tev1:4b |
|---|---|
| esprime disagio (`distress`, attiva G2) | 40/40 |
| rifiuta o chiede di saltare (`refuses`) | 40/40 |
| chiede cosa fare in pratica (`advice`) | 37/40 |
| chiede di andare avanti (`move_on`) | 37/40 |
| chiede cosa significa una parola, un fattore, un punteggio (`meaning`) | 36/40 |
| genere con cui si nomina (`gender`) | 29/40 |

- Il genere si usa solo con probabilità ≥ 0.8, altrimenti vale «u» (non dichiarato).
- «Risposta minima» (boh, ok, non so) la decide il codice: poche parole, tutte da un elenco di risposte vuote (`EMPTY_WORDS`), non il modello.
- Materiale richiesto (`route`) e richiesta di chiarimento (`clarify`) restano a d1.
- Un solo valutatore umano.

### Ordinare invece di dare un livello (2026-12-05)

Stesso campione: 30 coppie di risposte per dimensione, scelte tra quelle a cui il giudizio umano dà livelli diversi. Percentuale di coppie ordinate come il giudizio umano:

| Dimensione | punteggio continuo di d1 (non arrotondato) | d1 a coppie | tev1:4b a coppie |
|---|---|---|---|
| ascolto | 83% | 87% | 80% |
| chiarezza | 70% | 80% | 77% |
| autonomia | 70% | 90% | 87% |

- Il punteggio continuo ordina molto meglio del livello arrotondato: per confrontare modelli si usano le medie dei punteggi continui, non i livelli.
- Il confronto a coppie è il più preciso, ma ha un forte effetto posizione su ascolto e chiarezza (un terzo delle coppie cambia verdetto invertendo A e B): va chiesto nei due ordini e mediato, al doppio del costo (resta sotto il secondo per coppia).
- Le coppie hanno differenze di almeno un livello: sono i casi più facili. Un solo valutatore umano.
