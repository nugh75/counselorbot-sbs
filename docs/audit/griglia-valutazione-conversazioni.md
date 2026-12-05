# Griglia di valutazione delle conversazioni del counselor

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
