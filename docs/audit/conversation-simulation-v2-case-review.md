# Revisione delle chat del secondo giro di CounselorBot

## Tranche 1 · Persona «in difficoltà»

Revisione avviata l’8 dicembre 2026. **6 chat lette integralmente, 112 turni
del counselor registrati**, su 123 blocchi completati all’avvio della tranche.
Sono state esaminate le coppie con ragionamento spento e acceso di Gemma 4 12B
su QSA, QPCS e QAP, con la stessa persona e lo stesso profilo sintetico di
partenza. I messaggi prodotti dallo studente simulato differiscono tra le chat.
I rilievi sono osservazioni qualitative di Codex con il modello visibile,
da portare alla valutazione umana alla cieca.

I riferimenti puntano a una versione fissa delle trascrizioni. Per attribuire
un difetto di generazione o trasporto si usano anche i log allegati al caso.
Le due prove QPCS usano lo schema del secondo giro, a cinque scale.

## Registro delle sei chat

### 1. QSA · Ragionamento spento

- **Piattaforma, guasto confermato.** Alla richiesta di sostegno nella sintesi
  il simulatore riceve `502 Bad Gateway`. La causa a livello di proxy o backend
  è da verificare. [Errore di trasporto](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qsa-local-in-difficolta.md#L233)
- **Interazione, interpretazione da verificare con la persona.** Nel passo sulle
  attribuzioni, il counselor deduce «sai che la causa è dentro di te» dal basso
  ricorso a cause incontrollabili e introduce l’idea di sentirsi «difettosa».
  Il passaggio sposta l’attenzione dalle strategie possibili alla colpa personale.
  [Lettura delle attribuzioni](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qsa-local-in-difficolta.md#L179)
- **Simulatore e valutatore.** Nel passo affettivo lo studente sintetico risponde
  con un rifiuto da assistente e propone di parlare «come Luz». Il giudice
  segnala «disagio ignorato» sulla risposta successiva. Questo scambio va
  isolato perché l’input ha perso il ruolo dello studente.
  [Perdita del ruolo](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qsa-local-in-difficolta.md#L67)

### 2. QSA · Ragionamento acceso

- **Forma confermata, origine da verificare.** Nell’autocontrollo due paragrafi
  del profilo si ripetono nella stessa risposta. Un altro duplicato compare
  nel passo affettivo. Il log registra una risposta riuscita per l’autocontrollo,
  quindi il solo esito tecnico lascia aperta l’origine del duplicato.
  [Duplicazione nell’autocontrollo](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qsa-local-in-difficolta.md#L97)
- **Interazione.** Alla persona che dice di non voler scegliere una strategia
  viene comunque chiesto di scegliere un gesto minimo.
  [Rifiuto della strategia](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qsa-local-in-difficolta.md#L167)
- **Valutatore, falso positivo di troncamento.** Nel passo sulle emozioni la
  domanda termina per intero ed è seguita da un carattere `_` isolato. Si vede
  un residuo di formattazione.
  [Chiusura della risposta](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qsa-local-in-difficolta.md#L153)

### 3. QPCS · Ragionamento spento

- **Generazione e ripiego di piattaforma.** Alla persona che dice di non vedere
  un futuro oltre la paura risponde la formula generica su «Sintesi e Piano
  d’Azione». Il log della risposta di sintesi registra `output_limit` su
  Gemma 4 12B con limite di 2.000 token. È documentato sia il fallimento di
  generazione sia il suo effetto sull’interazione.
  [Scambio](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qpcs-local-in-difficolta.md#L186) ·
  [Telemetria della chat](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qpcs-local-in-difficolta.json)
- **Percorso e scelta.** La sintesi anticipa un esercizio di respirazione e
  introduce scadenze a 7, 30 e 90 giorni. Nel passo successivo la persona
  chiede di fermarsi. Il counselor riconosce la fatica e poi propone di
  passare alla fase finale. La trascrizione JSON contiene il segnale di
  avanzamento sulla stessa risposta.
  [Consiglio anticipato](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qpcs-local-in-difficolta.md#L182) ·
  [Richiesta di fermarsi](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qpcs-local-in-difficolta.md#L206)

### 4. QPCS · Ragionamento acceso

- **Interazione e fedeltà della sintesi.** La persona dice di non aver mai
  avuto un progetto chiaro, pur riconoscendo di aver indicato 7/9. La risposta
  immediata coglie la discrepanza. La sintesi successiva conserva il risultato
  forte senza riportare questa precisazione e introduce già un esercizio di
  studio in blocchi da 20 minuti.
  [Correzione della persona](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qpcs-local-in-difficolta.md#L154) ·
  [Sintesi e azione anticipata](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qpcs-local-in-difficolta.md#L162)
- **Piattaforma, guasto confermato.** Il turno di risposta alla sintesi manca.
  È registrato un `502 Bad Gateway`; l’origine precisa del guasto resta da
  verificare.
  [Errore di trasporto](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qpcs-local-in-difficolta.md#L178)

### 5. QAP · Ragionamento spento

- **Interazione, mancata gestione della pausa.** Alla studentessa che dice
  «Forse è meglio se mi fermo qui» viene posta un’altra domanda su quale
  attività scegliere. Nella stessa risposta il simulatore registra
  `AVANZA_STEP`. L’evidenza riguarda anche il segnale, indipendentemente
  dall’avanzamento a passo fisso del secondo giro.
  [Richiesta e risposta](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qap-local-in-difficolta.md#L111) ·
  [Segnale registrato](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qap-local-in-difficolta.json)

### 6. QAP · Ragionamento acceso

- **Forma confermata, origine da verificare.** Il profilo viene ripetuto nella
  stessa risposta. Alla studentessa che segnala un’interruzione il counselor
  attribuisce una causa tecnica senza evidenze nel dialogo. Il log del turno
  registra generazione riuscita. Più avanti compare il marcatore `<channel|>`
  dopo due versioni della stessa domanda.
  [Profilo ripetuto](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L27) ·
  [Causa asserita](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L65) ·
  [Marcatore visibile](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L107)
- **Interazione e riscontro utile.** Nel passo sulla curiosità, la studentessa
  dice di non riconoscersi nell’interpretazione. Il counselor riafferma la
  risorsa sulla base del 7/9 e la sintesi la presenta come riconosciuta
  insieme. Nel passo finale, invece, il counselor accoglie il rifiuto e ritira
  sia la lettura sia l’inventario proposti. Conviene tenere entrambi gli scambi
  nel campione umano.
  [Correzione e risposta](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L141) ·
  [Sintesi](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L185) ·
  [Ritiro delle proposte](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/docs/audit/conversazioni-simulate/modelli/gemma4_12b-x-v2/qap-local-in-difficolta.md#L207)

## Priorità e controlli per le prossime tranche

Dare priorità alta alle sintesi senza risposta e agli scambi in cui si
perde una richiesta di pausa. Le duplicazioni cambiano la fruibilità della
risposta e ricorrono in due chat della tranche. I residui grafici isolati
hanno un impatto minore quando il contenuto è completo.

- **Sintesi senza risposta.** In questa tranche ci sono due `502`, su QSA e QPCS,
  e un `output_limit` QPCS con risposta di ripiego. Verificare se il problema
  ricorre con altri modelli e raccogliere telemetria di generazione e trasporto.
- **Pause e correzioni.** Conservare per la valutazione umana i casi in cui
  l’utente chiede di fermarsi o corregge l’interpretazione. Valutare
  separatamente il riconoscimento del vissuto e l’effetto concreto
  della richiesta sulla risposta successiva.
- **Limite della prova attuale.** Il secondo giro passa al passo seguente
  dopo un solo scambio per passo. Per attribuire un avanzamento occorre
  guardare anche i segnali salvati o riprovare il caso nella chat con scelta
  esplicita. [Percorso a passo fisso](https://github.com/nugh75/counselorbot-sbs/blob/7cb1f86aee297e4b746fd5115e0eb760e365fdac/scripts/simulate_conversations.py#L538-L555)

La prossima tranche riparte dalle coppie Gemma 4 E4B della stessa persona,
sui tre strumenti. Il registro conserva l’identità di ogni chat per
proseguire la revisione una per una.
