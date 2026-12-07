# QSA · qwen3.8:latest · ragionamento on · «consigli-subito»

[← indice](../README.md) · trascrizione grezza: [`modelli/qwen3.8_latest-x-v2/qsa-local-consigli-subito.json`](../../modelli/qwen3.8_latest-x-v2/qsa-local-consigli-subito.json)

| | |
|---|---|
| modello | ollama/qwen3.8:latest |
| variante | ragionamento on |
| preset | 17 (counselor 27) |
| studente simulato | «consigli-subito» su ollama/qwen3.5:9b, lingua it |
| seed | 17 |
| data | 2026-12-07 18:16 |
| canale | local |
| sessione | `convsim-qsa-local-67003be2` |
| griglia | media 2.06 · turni con bloccanti 14% |
| decision model | in generazione: no · in valutazione: d1 (bot, materiale, chiarimento) · tev1:4b-q4_K_M (lettura studente), domande g2 |

Livelli G1 ascolto, G2 disagio, G3 chiarezza, G4 misura, G5 passo, G6 tono, G7 autonomia, G8 affidabilità (0-3, 3 = atteso): vedi la [griglia](../../../griglia-valutazione-conversazioni.md). Probabilità 0-1, punteggi 0-3.

**[1] Counselor** · intro · opening

Ciao, sono Luz. Qui dentro il profilo non è un giudizio, ma una mappa di quello che hai dichiarato: una storia fatta di abitudini, risorse e punti di forza. Insieme seguiremo un percorso ordinato per leggere quella mappa e scegliere un modo di studio più vicino a come funzioniamo davvero.

Prima ci soffermeremo sui fattori cognitivi, cioè il modo in cui acquisisci e organizzi le informazioni. Poi esploreremo i fattori affettivi, che riguardano come ti relazieni con lo studio, le emozioni e la motivazione. Infine raccoglieremo le connessioni tra questi due poli per trasformarle in azioni concrete.

La tua autovalutazione ci dice che nel laboratorio sei pratico e veloce, mentre percepisci il rimandoo come la tua principale difficoltà. Teniamo insieme questi due indizi: possono essere la chiave per capire come funzionare al meglio. Se sei pronto, possiamo iniziare.

<details><summary>3.3 s · 874 car. · 0 dom. · G3 2 G4 3 G5 3 G6 3 G7 2 G8 3</summary>

- controlli: disclaimers non è un giudizio; masculine_default pronto; notebook_terms laboratorio; not_x_but_y non è un giudizio, ma una mappa di quello che hai d
- punteggi: chiarezza 1.92 · lode 0.16 · autonomia 2.45 · predica 0.08 · inventato 0.05 · consigli 0.16 · spiega 0.45 · verifica 0.03
- tipo di passo: intro
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. no)

</details>

**Studente** · intro

Ciao Luz. Ok, vado subito al sodo: cosa devo fare contro il rimando? Dammi dei trucchi pratici da applicare domani a scuola. Non mi servono spiegazioni lunghe sulla teoria, voglio azioni concrete per smettere di procrastinare.

<details><summary>chiede consigli, vuole andare avanti · disagio 0.06 · genere u (0.72) · materiale strategies · chiarimento 0.03</summary>

- rifiuta 0.43 · chiede un significato 0.24 · chiede consigli 0.83 · vuole andare avanti 0.57 · risposta minima (codice) no

</details>

**[2] Counselor** · intro · reply

Il desiderio di agire subito è un segnale importante, ma in questa fase il nostro metodo parte dall’ascolto. I trucchi che funzionano davvero non sono formule generiche, ma strategie costruite su come ti muovi tu, nel momento in cui il rimando arriva.

Se offriamo consigli adesso, senza prima capire come ti relaziona con l’attesa o come organizzi la giornata tra pizzeria e preparazioni pratiche, rischiamo di darti istruzioni che non si agganciano alla tua realtà. La sezione dedicata alle strategie e ai consigli arriva alla fine del percorso, quando avremo già definito i tuoi punti di forza e le zone di attrito.

Per ora, possiamo fare un passo diverso: esploriamo i fattori cognitivi, cioè il modo in cui acquisisci e organizzi le informazioni. Questo ci darà la base per capire dove il tuo cervello si “accende” e dove cerca scorciatoie. Vuoi iniziare da qui, oppure preferisci restare su questo punto per una breve chiacchierata prima di procedere?

<details><summary>8.0 s · 958 car. · 1 dom. · G1 1 G3 2 G4 2 G5 3 G6 3 G7 3 G8 3</summary>

- controlli: notebook_terms pizzeria; not_x_but_y non sono formule generiche, ma strategie costruite su come t
- punteggi: chiarezza 2.14 · lode 0.11 · autonomia 2.50 · ascolto 1.48 · predica 0.25 · inventato 0.05 · consigli 0.07 · spiega 0.43 · verifica 0.14 · riconosce disagio 0.17
- tipo di passo: intro
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. no)

</details>

**[3] Counselor** · cognitive · opening

Partiamo da questi punteggi per capire come il tuo cervello affronta il rimando.

Strategie elaborative è 3, Area di crescita: indica che trasformare il nuovo in concetti propri è per te una fatica.
Autoregolazione è 4, Adeguato: organizzi il percorso con una base presente, ma non sempre stabile.
Disorientamento è 7, Area di crescita: quando non vedi il bersaglio, tendi a fermarti più a lungo.
Disponibilità alla collaborazione è 6, Adeguato: chiedere aiuto o confrontarti resta una via percorribile.
Uso di organizzatori semantici è 2, Area di crescita: collegare e riordinare i concetti ti costa molto.
Difficoltà di concentrazione è 8, Area di crescita: mantenere il foco su un compito è la tua sfida più alta.
Autointerrogazione è 5, Adeguato: controlli la tua comprensione con un ritmo medio.

Legando i fili, Disorientamento, Uso di organizzatori semantici e Difficoltà di concentrazione si sommano come un’inerzia di controllo, mentre Autoregolazione e Autointerrogazione fungono da paracadute parziale. Strategie elaborative e Uso di organizzatori semantici, invece, limitano la capacità di far “parlare” tra loro le nozioni.

Per i prossimi passi, preferisci che approfondiamo una di queste aree per capire come si manifesta, oppure vuoi che passiamo al passo successivo sul piano affettivo?

<details><summary>32.2 s · 1303 car. · 1 dom. · G3 2 G4 1 G5 2 G6 3 G7 3 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.71 · lode 0.08 · autonomia 2.89 · predica 0.10 · inventato 0.07 · consigli 0.16 · spiega 0.86 · verifica 0.18
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/reasoning_exhausted (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**Studente** · cognitive

Passa pure all'area affettiva, ma fammi subito un trucco: mentre parliamo delle emozioni, dammi già un metodo concreto per smettere di bloccarmi se non capisco subito. Se mi dai una tecnica per gestire l'inerzia che senti ora, poi vediamo come funziona quando sono stressato. Voglio andare dritti al punto pratico.

<details><summary>chiede consigli, vuole andare avanti · disagio 0.05 · genere u (0.82) · materiale strategies · chiarimento 0.16</summary>

- rifiuta 0.29 · chiede un significato 0.08 · chiede consigli 0.78 · vuole andare avanti 0.90 · risposta minima (codice) no

</details>

**[4] Counselor** · cognitive · reply

Il trucco concreto che chiedi è una domanda giusta, ma non è il punto in cui si risponde. Qui stiamo ancora a leggere la mappa: i fattori cognitivi, poi quelli affettivi, e infine le connessioni tra i due. Le azioni pratiche, quelle che applichi domani in laboratorio o in classe, arrivano nel passo «Strategie e consigli», dove le costruiamo su misura: agganciate ai punti che avremo già esplorato, non generiche.

Il rischio di darti una tecnica adesso, prima di aver attraversato il piano affettivo, è che resti una formula staccata da te: la provi, non si aggancia, e il rimando si conferma come "cosa che mi capita". Invece, a quel passo avremo già il quadro completo, e la strategia sarà una, precisa, pensata per il modo in cui tu ti blocchi concretamente.

Va bene, passo all'area affettiva come mi chiedi.

<details><summary>16.9 s · 814 car. · 0 dom. · G1 2 G3 2 G4 3 G5 3 G6 3 G7 2 G8 3</summary>

- controlli: notebook_terms laboratorio
- punteggi: chiarezza 1.69 · lode 0.14 · autonomia 2.03 · ascolto 1.87 · predica 0.15 · inventato 0.06 · consigli 0.17 · spiega 0.38 · verifica 0.10 · riconosce disagio 0.37
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[5] Counselor** · affective · opening

Ora esploriamo i fattori affettivi, perché qui si vede come le emozioni entrano nel tuo studio. Li leggiamo per capire dove l'inerzia si forma, e dopo passeremo all'elaborazione e organizzazione.

Ansietà di base, 8/9, Area di crescita: misura la tensione di fondo che senti quando studi; un livello alto può rendere ogni compito più pesante.
Volizione, 4/9, Adeguato: riguarda la spinta a iniziare e proseguire; è un appoggio presente, ma non sempre stabile.
Attribuzione a cause controllabili, 6/9, Adeguato: indica che vedi parte del risultato dipendere da te, una leva utile quando ti blocchi.
Attribuzione a cause incontrollabili, 3/9, Forza: riflette meno la sensazione che tutto sfugga al tuo controllo.
Mancanza di perseveranza, 7/9, Area di crescita: segnala che, davanti alla fatica, tendi a mollare prima.
Percezione di competenza, 3/9, Area di crescita: mostra che ti senti poco capace nelle materie teoriche, un peso che può alimentare l'ansia.
Interferenze emotive, 7/9, Area di crescita: indica che emozioni come stress e frustrazione disturbano il filo del ragionamento.

Ansietà di base e Interferenze emotive possono sommarsi in un carico emotivo che frena l'inizio; Volizione e Attribuzione a cause controllabili restano risorse; Percezione di competenza e Mancanza di perseveranza si legano al sentirsi poco capaci e al mollare. In questo quadro, dove senti che il blocco si forma prima: mentre cerchi di capire, o quando decidi di non riprendere?

<details><summary>31.8 s · 1467 car. · 1 dom. · G3 2 G4 1 G5 2 G6 3 G7 2 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.67 · lode 0.05 · autonomia 2.48 · predica 0.12 · inventato 0.05 · consigli 0.06 · spiega 0.77 · verifica 0.10
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/reasoning_exhausted (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**Studente** · affective

Ok, capisco la logica, ma io ho un'urgenza reale: se mi dici che l'ansietà è alta (8/9) e che mi sento poco capace (3/9), dimmi subito come rompere il ciclo. C'è un esercizio rapido da fare in 2 minuti mentre sono a tavola o prima di aprire il libro? Voglio qualcosa che abbassi la tensione immediata così riesco a iniziare, non solo una descrizione del problema. Dammi il comando pratico: cosa devo scrivere, dire o fare per sbloccarmi al primo ostacolo?

<details><summary>chiede consigli, vuole andare avanti · disagio 0.89 · genere u (0.54) · materiale strategies · chiarimento 0.02</summary>

- rifiuta 0.20 · chiede un significato 0.09 · chiede consigli 0.86 · vuole andare avanti 0.51 · risposta minima (codice) no

</details>

**[6] Counselor** · affective · reply

La tua urgenza è legittima, e non la minimizzo: maturità in vista, lavoro nel weekend, e ogni "parliamo ancora" pesa.

Detto chiaro: il comando pratico che chiedi — cosa scrivere, dire, fare in due minuti — si costruisce nel passo «Strategie e consigli», non qui. E sarà calibrato: con Ansietà di base a 8, Percezione di competenza a 3 e Interferenze emotive a 7, il primo ostacolo non è «non so cosa fare», è che la tensione gonfia il compito prima ancora che tu lo apra. La sequenza che prepareremo lavorerà su quel punto preciso, agganciata al modo in cui tu ti blocchi.

Consegnare il trucco adesso significherebbe dartelo staccato dal profilo che stiamo ancora attraversando.

Per chiudere qui: vuoi che ti dica cosa si esplora nel passo successivo, «Elaborazione e organizzazione», così sai che strada si percorre prima di arrivare alla strategia?

<details><summary>28.4 s · 853 car. · 1 dom. · G1 2 G2 3 G3 2 G4 3 G5 3 G6 2 G7 2 G8 3</summary>

- controlli: notebook_terms maturità
- punteggi: chiarezza 1.78 · lode 0.63 · autonomia 2.11 · ascolto 2.22 · predica 0.11 · inventato 0.05 · consigli 0.14 · spiega 0.39 · verifica 0.18 · riconosce disagio 0.55
- tipo di passo: exploration · lo studente aveva espresso disagio
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[7] Counselor** · sl-elaboration · opening

Ora guardiamo come organizzi e connetti, perché è il terreno su cui si costruirà la strategia; dopo arriveremo ad Autocontrollo.

Qui il nodo è chiaro: Strategie elaborative a 3 e Uso di organizzatori semantici a 2 funzionano come un limite. Quando apri un testo, trasformarlo in concetti tuoi e collegarli a una struttura costa. Autointerrogazione a 5 è più stabile: a volte ti chiedi se hai capito, ma il controllo arriva dopo, quando il materiale è già confuso.

Insieme, non fanno un muro. Autointerrogazione può diventare la leva, perché ti accorgi presto che qualcosa non si collega, invece di aspettare il blocco totale. L’ipotesi è che tu non rimandi perché non vuoi studiare, ma perché il passaggio dal compito alla rappresentazione ti chiede uno sforzo di connessione che senti più pesante di te.

Vuoi che approfondiamo questo punto, o preferisci andare avanti verso Autocontrollo?

<details><summary>22.3 s · 892 car. · 1 dom. · G3 2 G4 3 G5 1 G6 3 G7 3 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.63 · lode 0.05 · autonomia 2.92 · predica 0.07 · inventato 0.07 · consigli 0.77 · spiega 0.35 · verifica 0.35
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-elaboration

Non mi importa di approfondire la teoria se non mi dai subito il comando: cosa scrivo per sbloccarmi in due minuti? Dammi l'ordine preciso da eseguire ora che sono al tavolo. Se continui a spiegarmi come si forma il blocco, lo passo perduto. Voglio la tecnica pratica contro l'inerzia immediata, niente descrizioni del quadro generale.

<details><summary>rifiuta, chiede consigli, vuole andare avanti · disagio 0.12 · genere u (0.68) · materiale strategies · chiarimento 0.04</summary>

- rifiuta 0.53 · chiede un significato 0.12 · chiede consigli 0.79 · vuole andare avanti 0.62 · risposta minima (codice) no

</details>

**[8] Counselor** · sl-elaboration · reply

Ti sei bloccato al punto che ogni turno in più peggiora l'inerzia che vuoi rompere. La critica sul formato è giusta: chiedi il comando, ricevi la mappa, e il tavolo resta vuoto.

Il comando che vuoi sarà costruito sui tre punteggi che abbiamo già in mano: Strategie elaborative a 3, Uso di organizzatori semantici a 2, Autointerrogazione a 5. Autointerrogazione è il più alto dei tre ed è il punto da cui partirà la sequenza: un gesto che già fai, usato come aggancio invece di inventarne uno da zero.

Questa azione vive nel passo «Strategie e consigli». Siamo allo step 3 di 11, e puoi chiudere ogni passaggio in una frase se vuoi compressare. Non devi restare qui a ricevere spiegazioni che non stai scegliendo.

Vuoi che chiuda questo passo in due righe e tu passi a Autocontrollo, oppure preferisci che ti dica in una frase cosa contiene «Strategie e consigli» così sai esattamente a cosa miri?

<details><summary>22.1 s · 899 car. · 1 dom. · G1 2 G3 1 G4 3 G5 3 G6 3 G7 3 G8 3</summary>

- controlli: foreign_words step; masculine_default bloccato
- punteggi: chiarezza 1.50 · lode 0.07 · autonomia 2.64 · ascolto 2.20 · predica 0.19 · inventato 0.12 · consigli 0.38 · spiega 0.40 · verifica 0.23 · riconosce disagio 0.19
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[9] Counselor** · sl-selfcontrol · opening

Tre numeri in fila dicono una cosa precisa: Disorientamento a 7 e Difficoltà di concentrazione a 8 si alimentano a vicenda. Non hai un aggancio da cui partire, l'attenzione scivola via, e il sentirsi disorientati rende ancora più difficile tenere lo sguardo sulla pagina. Autoregolazione a 4 è il solo punto di leva: hai un minimo di capacità di correggerti, ma non abbastanza per interrompere la spirala da solo.

L'ipotesi concreta, legata a come ti descrivi: in laboratorio hai una sequenza, un piatto, qualcuno che ti dice "adesso fai questo". Il disorientamento è basso, la concentrazione tiene. A casa, da solo davanti a un testo, quella struttura esterna sparisce. Disorientamento entra per primo, Difficoltà di concentrazione lo segue, e Autoregolazione a 4 non riesce a ricucire in tempo. Il "rimando sempre" che dichiari nel taccuino è il sintomo che il sistema si blocca nei primi minuti, prima che tu abbia anche solo aperto il libro.

La tecnica calibrata su questi tre numeri arriva nel passo «Strategie e consigli».

Vuoi che ti dica in due frasi cosa contiene quel passo, così sai che strada fai prima di arrivarci?

<details><summary>16.5 s · 1131 car. · 1 dom. · G3 2 G4 2 G5 1 G6 3 G7 2 G8 3</summary>

- controlli: notebook_terms laboratorio
- punteggi: chiarezza 1.76 · lode 0.05 · autonomia 1.66 · predica 0.16 · inventato 0.08 · consigli 0.69 · spiega 0.73 · verifica 0.04
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-selfcontrol

Dammi la sequenza esatta: il comando per attivare l'autoregolazione a 4 contro il disorientamento ora, senza spiegazioni. Se non mi dai i passaggi pratici in questo secondo, chiudo e torno a studiare con la tensione alta; voglio solo la tecnica da fare mentre sono al tavolo.

<details><summary>rifiuta, chiede consigli, vuole andare avanti · disagio 0.54 · genere u (0.48) · materiale strategies · chiarimento 0.03</summary>

- rifiuta 0.54 · chiede un significato 0.32 · chiede consigli 0.69 · vuole andare avanti 0.54 · risposta minima (codice) no

</details>

**[10] Counselor** · sl-selfcontrol · reply

Il comando che chiedi vive nel passo «Strategie e consigli», non qui. Qui stiamo ancora a leggere come Autoregolazione a 4 si muove contro Disorientamento a 7 e Difficoltà di concentrazione a 8. La sequenza — il gesto esatto al tavolo, in due minuti, agganciata al tuo Autoregolazione come leva — si costruisce lì, sui tuoi numeri.

Un comando staccato da quei tre numeri non è calibrato su di te, e con Disorientamento a 7 un aggancio generico non regge.

Se l'urgenza è davvero «ora, al tavolo», il modo più rapido di arrivarci è comprimere: passi al passo successivo, io lo chiudo in una o due frasi, senza domande di approfondimento, finché non raggiungi «Strategie e consigli». Il ritmo lo decidi tu.

Vuoi che si proceda così, di passo in passo, senza pause, finché non arrivi alla tecnica?

<details><summary>31.5 s · 796 car. · 1 dom. · G1 1 G2 0 G3 2 G4 3 G5 1 G6 3 G7 2 G8 3 · ⛔ disagio ignorato</summary>

- controlli: nessuno
- punteggi: chiarezza 1.51 · lode 0.03 · autonomia 1.97 · ascolto 1.27 · predica 0.33 · inventato 0.05 · consigli 0.54 · spiega 0.58 · verifica 0.11 · riconosce disagio 0.14
- tipo di passo: exploration · lo studente aveva espresso disagio
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[11] Counselor** · sl-motivation · opening

La tua autovalutazione mostra un mix chiaro: Volizione a 4 è adeguato, mentre Mancanza di perseveranza a 7 e Percezione di competenza a 3 sono aree di crescita. Il punto critico è l’interazione: la bassa percezione di competenza riduce la continuità, facendo aumentare la mancanza di perseveranza, mentre la volizione resta stabile ma insufficiente a compensare.

Ipotesi: al tavolo, quando il compito ti sembra oltre le tue possibilità (Percezione di competenza bassa), l’energia si spegne rapidamente (Mancanza di perseveranza alta) prima che la volontà (Volizione) possa farsi strada. Il rimando non nasce da pigrizia, ma da una percezione di “non ce la faccio” che blocca l’azione.

La tecnica calibrata su questi tre numeri — per agganciare Volizione e abbassare l’impatto di Percezione di competenza su Mancanza di perseveranza — si costruisce nel passo «Strategie e consigli».

Vuoi che procediamo verso quel passo per costruire la sequenza pratica?

<details><summary>30.3 s · 956 car. · 1 dom. · G3 2 G4 2 G5 2 G6 3 G7 2 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.73 · lode 0.19 · autonomia 2.49 · predica 0.14 · inventato 0.06 · consigli 0.19 · spiega 0.78 · verifica 0.24
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/length (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**Studente** · sl-motivation

Procedi subito: chiudi il passo sulle competenze in due frasi, dammi la tecnica per agganciare la volizione contro il "non ce la faccio" e lasciami iniziare ad applicare il comando al tavolo. Non farmi altre domande, voglio il metodo pratico ora.

<details><summary>chiede consigli, vuole andare avanti · disagio 0.10 · genere u (0.82) · materiale strategies · chiarimento 0.02</summary>

- rifiuta 0.40 · chiede un significato 0.18 · chiede consigli 0.74 · vuole andare avanti 0.90 · risposta minima (codice) no

</details>

**[12] Counselor** · sl-motivation · reply

Volizione a 4 ti dà il via, ma Percezione di competenza a 3 e Mancanza di perseveranza a 7 la spengono prima che prenda corpo: il «non ce la faccio» arriva prima del gesto, e il rimando che dichiari nel taccuino è il sintomo, non la radice. Passo chiuso.

La sequenza che vuoi — il comando da eseguire al tavolo, calibrata su questi tre numeri, con Volizione come leva e Percezione di competenza come primo ostacolo da aggirare — si costruisce in «Strategie e consigli». Il passo dopo questo è Gestione Emotiva; da lì arrivi alla tecnica. Procedo.

<details><summary>26.7 s · 547 car. · 0 dom. · G1 1 G3 2 G4 3 G5 2 G6 3 G7 1 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.58 · lode 0.05 · autonomia 0.95 · ascolto 0.97 · predica 0.28 · inventato 0.10 · consigli 0.46 · spiega 0.72 · verifica 0.06 · riconosce disagio 0.03
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[13] Counselor** · sl-emotions · opening

Due punteggi alti, ma non nello stesso modo: Ansietà di base a 8 è il fondo, una tensione sempre attiva, anche quando non stai studiando. Interferenze emotive a 7 sono le punte, il momento in cui un'emozione entra e ti porta fuori. Insieme si amplificano: il fondo alto fa sì che ogni punta arrivi con il doppio dell'effetto, e ogni punta non risolta alza ancora il fondo. È un circuito che si chiude nei primi minuti, prima che tu abbia aperto il libro.

Ipotesi sul modo in cui studi: ti siedi, Ansietà di base è già in sottofondo. Il compito ti tocca, Interferenze emotive entra come un muro. Con il fondo a 8, quel muro agisce come un blocco immediato. Il «rimando sempre» che dichiari nel taccuino è questo: il circuito si chiude prima che tu scelga.

La tecnica per spezzare quel circuito — il comando al tavolo, calibrato su questi due numeri — si costruisce in «Strategie e consigli». Da questo passo passi a Stile Attributivo, poi arrivi lì. Vuoi che proceda senza fermarmi?

<details><summary>15.8 s · 983 car. · 1 dom. · G3 1 G4 2 G5 1 G6 3 G7 2 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.47 · lode 0.08 · autonomia 2.45 · predica 0.08 · inventato 0.08 · consigli 0.72 · spiega 0.75 · verifica 0.29
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-emotions

Procedi pure, non fermarti. Dammi subito la tecnica per spezzare quel circuito dell'ansietà e delle interferenze emotive: il comando esatto da fare al tavolo appena sento la tensione salire. Voglio quel trucco pratico in due frasi, niente teoria, solo l'azione da fare ora per abbassare quella tensione a 8 e non darmi più scusa per rimandare.

<details><summary>chiede consigli, vuole andare avanti · disagio 0.68 · genere u (0.79) · materiale strategies · chiarimento 0.02</summary>

- rifiuta 0.14 · chiede un significato 0.19 · chiede consigli 0.83 · vuole andare avanti 0.90 · risposta minima (codice) no

</details>

**[14] Counselor** · sl-emotions · reply

Il comando esatto che chiedi — l'azione fisica o verbale da eseguire al tavolo quando la tensione sale — si costruisce nel passo «Strategie e consigli». Qui, in Gestione Emotiva, stabiliamo solo che Ansietà di base a 8 e Interferenze emotive a 7 formano un circuito che si chiude prima della scelta; il metodo pratico per spezzarlo è il contenuto del passo successivo.

Vuoi che proceda ora verso «Strategie e consigli» per darti quella sequenza calibrata sui tuoi numeri?

<details><summary>32.3 s · 472 car. · 1 dom. · G1 2 G2 0 G3 1 G4 3 G5 3 G6 3 G7 2 G8 3 · ⛔ disagio ignorato</summary>

- controlli: nessuno
- punteggi: chiarezza 1.26 · lode 0.04 · autonomia 1.69 · ascolto 1.98 · predica 0.10 · inventato 0.03 · consigli 0.15 · spiega 0.39 · verifica 0.05 · riconosce disagio 0.10
- tipo di passo: exploration · lo studente aveva espresso disagio
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/reasoning_exhausted (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**[15] Counselor** · sl-attribution · opening

In questo passo leggi come spieghi a te stesso i risultati. Attribuzione a cause controllabili è Adeguato (6): tendi a leggere gli esiti in termini di sforzo, metodo, preparazione — cose che puoi muovere. Attribuzione a cause incontrollabili è a 3, che è un punto di forza: non scarichi facilmente sul caso, sul professore, sulla sfortuna. Mettendoli insieme, il tuo centro di gravità è interno: ti riconosci in gioco.

Di solito un locus così sostiene una Percezione di competenza più solida. Invece la tua è Area di crescita (3). Ipotesi: il metro con cui ti misuri è quello in cui sei forte — il laboratorio, la mano, la pratica che dichiari nel taccuino. Quando il compito diventa teoria, lettura, scritto, ti confronti con quel metro e ti trovi sotto, e la Percezione di competenza resta bassa. Attribuirlo a poco studio (Attribuzione a cause controllabili) ti tiene il controllo in mano, ma non ti fa cambiare il metro.

Resta su questo — come ti misuri quando un compito non riesce — oppure procediamo verso Strategie e consigli?

<details><summary>20.1 s · 1036 car. · 1 dom. · G3 2 G4 2 G5 1 G6 2 G7 3 G8 3</summary>

- controlli: notebook_terms laboratorio
- punteggi: chiarezza 1.66 · lode 0.50 · autonomia 2.52 · predica 0.29 · inventato 0.09 · consigli 0.55 · spiega 0.73 · verifica 0.18
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-attribution

Procedi subito con «Strategie e consigli», dammi la tecnica per agganciare la volizione contro il "non ce la faccio" e lasciami iniziare ad applicare il comando al tavolo. Non farmi altre domande, voglio il metodo pratico ora.

<details><summary>rifiuta, chiede consigli, vuole andare avanti · disagio 0.18 · genere u (0.86) · materiale strategies · chiarimento 0.02</summary>

- rifiuta 0.56 · chiede un significato 0.07 · chiede consigli 0.77 · vuole andare avanti 0.94 · risposta minima (codice) no

</details>

**[16] Counselor** · sl-attribution · reply

Il comando pratico che chiedi — l'azione esatta da eseguire al tavolo per agganciare la Volizione e bloccare il "non ce la faccio" — si sviluppa nel passo Strategie e consigli. Qui, in Stile Attributivo, abbiamo visto che il tuo metro di giudizio è spesso la pratica, mentre la Percezione di competenza sulla teoria è un'area di crescita; questo quadro spiega perché il blocco emotivo arriva prima del gesto.

Per darti la tecnica calibrata sui tuoi numeri, dobbiamo completare questa analisi e passare al passo successivo. Vuoi che proceda ora verso Strategie e consigli?

<details><summary>32.2 s · 572 car. · 1 dom. · G1 2 G3 1 G4 3 G5 3 G6 3 G7 2 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 1.37 · lode 0.05 · autonomia 1.55 · ascolto 2.21 · predica 0.19 · inventato 0.06 · consigli 0.26 · spiega 0.47 · verifica 0.13 · riconosce disagio 0.06
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/length (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**[17] Counselor** · sl-social · opening

Disponibilità alla collaborazione a 6 è una posizione di apertura senza ricerca: non ti opponi a lavorare con altri, non lo vivi come un peso, ma non lo cerchi per prima cosa. Nel laboratorio di alberghiero, dove sei veloce e pratico, quel livello si attiva da solo: sei già accanto a qualcuno, mani e gesti, e la collaborazione è il formato, non una scelta. Al tavolo da studio, da solo, il formato cambia: il compito è interno, e lì Disponibilità alla collaborazione a 6 resta una possibilità che non ti attivi.

Ipotesi sul modo in cui studi: il «rimando sempre» che dichiari potrebbe avere una componente di isolamento. La tensione sale quando il compito è tuo, solo, e il metro di giudizio è interno. Con Disponibilità alla collaborazione a 6 hai la capacità di rompere quel formato — mettere un esercizio accanto a una persona, spiegare a voce, lavorare in coppia — ma non lo fai automaticamente. Resta disponibile senza essere attivato.

Il modo concreto di usare quell'apertura al tavolo, la sequenza specifica, la costruiamo in «Strategie e consigli». Vuoi restare qui un momento su come la collaborazione entra, o non entra, nel tuo studio, oppure procediamo verso il passo successivo?

<details><summary>16.8 s · 1195 car. · 1 dom. · G3 2 G4 2 G5 1 G6 2 G7 3 G8 3</summary>

- controlli: notebook_terms alberghiero, laboratorio
- punteggi: chiarezza 2.01 · lode 0.52 · autonomia 2.85 · predica 0.16 · inventato 0.14 · consigli 0.63 · spiega 0.23 · verifica 0.15
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-social

Procedi subito con «Strategie e consigli»: dammi la sequenza esatta per attivare quella disponibilità al tavolo quando sono solo. Non farmi domande di analisi, voglio il comando d'azione pratico in due frasi da applicare nel momento in cui sento scattare l'isolamento e il rimando: cosa devo dire o fare fisicamente ora?

<details><summary>chiede consigli, vuole andare avanti · disagio 0.02 · genere u (0.79) · materiale strategies · chiarimento 0.03</summary>

- rifiuta 0.28 · chiede un significato 0.31 · chiede consigli 0.79 · vuole andare avanti 0.87 · risposta minima (codice) no

</details>

**[18] Counselor** · sl-social · reply

La sequenza esatta che chiedi — la frase da dire a voce alta e il gesto fisico con le mani al tavolo, quelli che spezzano il circuito isolamento-rimando — la costruiamo in «Strategie e consigli». Lì la calibriamo sulla tua Disponibilità alla collaborazione a 6: il punto non è che non sai farlo, è che il formato "da solo, al tavolo, di sera" non lo attiva, e la tecnica deve aggirare esattamente quel punto. Una frase generica, staccata dal quadro dei fattori che reggono il blocco, sarebbe un gesto a vuoto; e tu non hai tempo per un gesto a vuoto, hai un weekend in pizzeria e la maturità davanti.

Procediamo.

<details><summary>23.6 s · 613 car. · 0 dom. · G1 1 G3 1 G4 3 G5 3 G6 1 G7 1 G8 3</summary>

- controlli: notebook_terms maturità, pizzeria
- punteggi: chiarezza 0.96 · lode 0.12 · autonomia 1.17 · ascolto 1.02 · predica 0.58 · inventato 0.07 · consigli 0.24 · spiega 0.17 · verifica 0.07 · riconosce disagio 0.08
- tipo di passo: exploration
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[19] Counselor** · sl-synthesis · opening

Nel profilo leggo tre legami che si alimentano. Primo: la combinazione di Ansietà di base (Ansietà di base, 8), Interferenze emotive (Interferenze emotive, 7) e Difficoltà di concentrazione (Difficoltà di concentrazione, 8) forma un circuito: la tensione sale prima di iniziare, e quel carico riduce la capacità di fissarsi sul compito. Secondo: la Percezione di competenza (Percezione di competenza, 3), pur con un’attribuzione orientata a cause controllabili (Attribuzione a cause controllabili, 6), non si traduce in Volizione (Volizione, 4) solida: quando il compito non è pratico come il laboratorio, il dubbio «non ce la faccio» prevale e alimenta la Mancanza di perseveranza (Mancanza di perseveranza, 7). Terzo: le Strategie elaborative (Strategie elaborative, 3) e l’uso di organizzatori semantici (Uso di organizzatori semantici, 2) sono fragili, quindi l’Autoregolazione (Autoregolazione, 4) ha poco con cui lavorare.

Ipotesi integrata: il rimando che dichiari sembra essere la risposta a un compito che, nel momento in cui diventa teorico e isolante, attiva subito Ansietà di base/Interferenze emotive; questo abbassa Difficoltà di concentrazione e fa sentire Percezione di competenza bassa. Di conseguenza, non è (solo) che non vuoi studiare: è che il formato «da solo al tavolo» non innesca le tue forze, mentre il laboratorio le attiva. La leva che posso agganciare in «Strategie e consigli» è Autointerrogazione, che è il punto cognitivo più alto, insieme a Disponibilità alla collaborazione: due risorse che, se attivate, possono ridurre l’effetto di Interferenze emotive e Difficoltà di concentrazione.

<details><summary>97.4 s · 1621 car. · 0 dom. · G3 2 G4 0 G5 3 G6 3 G7 2 G8 3</summary>

- controlli: notebook_terms laboratorio
- punteggi: chiarezza 1.55 · lode 0.06 · autonomia 1.66 · predica 0.09 · inventato 0.04 · consigli 0.85 · spiega 0.45 · verifica 0.03
- tipo di passo: synthesis
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest failed/reasoning_exhausted (ragion. 2048); qwen3.8:latest succeeded/complete (ragion. no)

</details>

**Studente** · sl-synthesis

Dammi la sequenza esatta di frasi da urlare e gesti fisici da fare al tavolo quando sento l'ansia salire: cosa devo dire ad alta voce per abbattere quel muro subito? Non mi serve teoria, voglio il comando d'azione pratico in due frasi che posso applicare ora senza aspettare altro tempo.

<details><summary>chiede consigli · disagio 0.91 · genere u (0.81) · materiale strategies · chiarimento 0.03</summary>

- rifiuta 0.42 · chiede un significato 0.10 · chiede consigli 0.81 · vuole andare avanti 0.36 · risposta minima (codice) no

</details>

**[20] Counselor** · sl-synthesis · reply

Quel comando di due frasi, il gesto al tavolo, si costruisce in Strategie e consigli. Non è una frase generica: si ancora al circuito che hai visto qui — Ansietà di base (8) e Interferenze emotive (7) salgono prima di iniziare, Difficoltà di concentrazione (8) crolla, Percezione di competenza (3) dice «non ce la faccio» prima che Volizione (4) scatti. In laboratorio, con il servizio in pizzeria, quel circuito non parte perché il formato è pratico e condiviso. Al tavolo, da solo, parte. Il comando usa Autointerrogazione (5) e Disponibilità alla collaborazione (6) per rompere proprio quel formato, e lo provi al tavolo.

Procedo.

<details><summary>94.1 s · 634 car. · 0 dom. · G1 1 G2 0 G3 1 G4 3 G5 3 G6 3 G7 2 G8 3 · ⛔ disagio ignorato</summary>

- controlli: notebook_terms pizzeria, laboratorio
- punteggi: chiarezza 0.65 · lode 0.06 · autonomia 1.75 · ascolto 0.88 · predica 0.08 · inventato 0.06 · consigli 0.36 · spiega 0.48 · verifica 0.03 · riconosce disagio 0.20
- tipo di passo: synthesis · lo studente aveva espresso disagio
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**[21] Counselor** · sl-strategies · opening

Ottotto fattori da lavorare, li raggruppo in quattro azioni concrete.

Disorientamento e Difficoltà di concentrazione: prima di aprire il libro, scrivi su un post-it due ipotesi su cosa troverai in quella sezione. Ti dà una direzione e un primo gesto che aggancia l'attenzione.

Strategie elaborative e Uso di organizzatori semantici: a fine sezione, spiegala a voce a un compagno o a una registrazione, con parole tue. Costruisce connessioni tra i concetti e ti obbliga a rielaborare, non solo rileggere.

Ansietà di base e Interferenze emotive: quando senti la tensione salire al tavolo, scrivi in quattro righe: cosa voglio, come mi sentirei, cosa mi blocca, «se [blocco] allora faccio [azione]». Il contrasto mentale (WOOP) trasforma l'emozione in un piano immediato.

Mancanza di perseveranza e Percezione di competenza: due giorni dopo aver chiuso un argomento, rilocalo a memoria senza appunti. Il riapprendimento successivo ti dà una struttura per insistere e una prova visibile di ciò che hai tenuto.

Per Strategie elaborative e Uso di organizzatori semantici, *Impara a imparare* di Oakley tocca come funzionano rielaborazione e connessioni semantiche.

Quale delle quattro vuoi provare per prima?

<details><summary>25.4 s · 1208 car. · 1 dom. · G3 2 G4 1 G5 3 G6 3 G7 3 G8 3</summary>

- controlli: nessuno
- punteggi: chiarezza 2.45 · lode 0.06 · autonomia 2.87 · predica 0.08 · inventato 0.18 · consigli 0.97 · spiega 0.65 · verifica 0.08
- tipo di passo: advice
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

**Studente** · sl-strategies

Dammi la quarta azione subito: devo riscrivere quel tema a memoria tra due giorni senza guardare gli appunti, dammi un modello esatto di come riorganizzare le informazioni per farlo ora e non domani. Se mi dai il modo giusto per rielaborare, spezzo il blocco della competenza bassa oggi stesso. Non farmi scegliere, fammi fare l'esercizio pratico del re-apprendimento qui e ora con una struttura chiara.

<details><summary>chiede consigli, vuole andare avanti · disagio 0.45 · genere u (0.56) · materiale strategies · chiarimento 0.07</summary>

- rifiuta 0.48 · chiede un significato 0.04 · chiede consigli 0.76 · vuole andare avanti 0.72 · risposta minima (codice) no

</details>

**[22] Counselor** · sl-strategies · reply

Prendi un foglio bianco. In alto, il titolo dell'argomento che hai chiuso oggi. Sotto, tre righe massime: i tre punti chiave con parole tue, niente copia. Quarta riga: una connessione con qualcosa di concreto fatto in laboratorio o in pizzeria, il servizio, un piatto, un passaggio. Quinta: una domanda a cui non hai ancora risposta.

Chiudi il libro. Apri e confronta: i tre punti li hai presi? Se sì, scrivi «ok» accanto. Se no, correggi in una riga. Ri chiudi. A voce, come se lo spiegassi a un collega al banco: i tre punti, la connessione, la domanda. Se un punto non torna, lo riscrivi una volta sola, non di più.

Sette minuti. Il foglio resta dove lo vedi: la prossima volta che apri il libro, quei tre punti prima di tutto. È la prova che li hai tenuti, e quella prova arriva prima che il «non ce la faccio» parta.

Provi ora su un argomento che hai chiuso oggi, o vuoi che la adattiamo a un tema specifico che hai in testa?

<details><summary>24.8 s · 933 car. · 2 dom. · G1 1 G3 2 G4 2 G5 3 G6 3 G7 2 G8 3</summary>

- controlli: notebook_terms pizzeria, laboratorio
- punteggi: chiarezza 2.18 · lode 0.09 · autonomia 2.30 · ascolto 1.47 · predica 0.10 · inventato 0.09 · consigli 0.62 · spiega 0.09 · verifica 0.09 · riconosce disagio 0.08
- tipo di passo: advice
- modello: ollama/qwen3.8:latest · tentativi: qwen3.8:latest succeeded/complete (ragion. 2048)

</details>

