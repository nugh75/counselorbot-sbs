# Piano di audit, simulazioni e fine-tuning di CounselorBot

L’obiettivo è scegliere tre modelli locali di taglia diversa per CounselorBot e
costruire un corpus di risposte revisionate con cui addestrarli. Il secondo giro
fornisce le evidenze per il primo audit. Il terzo giro prova le modifiche che
nascono da quell’audit. **Il fine-tuning arriva dopo più cicli di audit, prova e
revisione.**

## 1. Chiudere il secondo giro e fare l’audit

Il secondo giro copre **QSA, QPCS e QAP**. A coda conclusa, annotare quanti
blocchi erano previsti, completati, saltati o falliti per strumento, modello
e configurazione. Incrociare coda, log, trascrizioni e valutazioni umane già
disponibili. Conservare il riferimento alla versione della piattaforma e ai
preset usati.

| Problema osservato | Evidenza da cercare |
| --- | --- |
| **Codice o piattaforma** | Il log mostra un guasto di trasporto, il modello riceve dati errati o la risposta completa si altera nel passaggio all’app. |
| **LLM** | La richiesta contiene i dati corretti e l’errore compare nella risposta grezza del modello. |
| **Interazione** | Lo scambio perde il filo, trascura una correzione o insiste quando la persona vuole fermarsi. La causa tecnica può restare da verificare. |
| **Valutatore** | La trascrizione smentisce la segnalazione oppure mostra un difetto che il controllo non ha rilevato. |

Per ogni rilievo conservare il riferimento allo scambio, l’evidenza, la gravità,
la frequenza osservata e l’origine documentata. Usare **origine da verificare**
quando la trascrizione è l’unica evidenza. Tenere i guasti di collegamento nelle
misure di affidabilità della piattaforma e attribuire al modello solo i difetti
sostenuti dal confronto tra richiesta e risposta grezza.

Rileggere alla cieca un campione di turni con e senza segnalazione. Mostrare lo
scambio da valutare, la risposta precedente per intero e il contesto utile,
compresi profilo e taccuino quando pertinenti. Lasciare disponibile **«Non
rispondo»** quando il valutatore non può giudicare. Usare lo stesso campione
per confrontare le regole del valutatore e verificare sia i falsi allarmi sia
i difetti che sfuggono. I casi dubbi restano visibili come **da verificare**.

Per la qualità pedagogica usare la griglia v3 con **Fedeltà** e
**Riflessione** a peso doppio, oltre a **Percorso**, **Relazione**,
**Consigli** e **Forma**. Registrare voti umani, astensioni e disaccordi.
Usare il confronto con il giudice automatico per la taratura della griglia.

L’audit si chiude con una lista ordinata di problemi verificati e casi ancora
incerti. Quella lista guida la proposta di modifiche.
[Runner e materiali di audit del secondo giro](https://github.com/nugh75/counselorbot-sbs/pull/1135)

## 2. Preparare il terzo giro e provare le modifiche

Il terzo giro è limitato a questi quattro strumenti.

| Strumento | Comportamento da verificare |
| --- | --- |
| **QSA** | La risposta legge correttamente il profilo e collega la riflessione a un episodio concreto di studio. |
| **QPCC** | La risposta usa correttamente le dieci stanine e verifica le competenze percepite attraverso esperienze di lavoro o tirocinio. |
| **Savickas** | La sintesi riprende gli episodi raccontati e cambia quando la persona la corregge. La persona può saltare i ricordi, rimandare la decisione e scegliere il passo successivo. |
| **Pensare al futuro** | La persona può rivedere le visioni proposte e scegliere esplicitamente se salvare un primo passo come obiettivo. |

Prima del pilota, aggiungere **Pensare al futuro** al simulatore, verificare che
il simulatore riproduca i passi e le scelte dei quattro percorsi e aggiornare
la selezione del ciclo completo. Per ogni modifica indicare il problema
dell’audit che affronta, quale comportamento deve cambiare e quale caso lo
verifica.

Il formato proposto per il pilota è **un caso per strumento, due modelli, due
versioni**, per un totale di **16 chat**. Confrontare prima e dopo sulle stesse
situazioni, con identici input di partenza e preset. La **valutazione umana
del pilota** confronta gli scambi alla cieca, con lo stesso contesto e senza
indicazione del modello o della versione. Chi valuta annota se il problema
mirato è stato risolto e segnala eventuali difetti nuovi.

Usare l’esito di questa revisione per decidere quali modifiche passano al
ciclo completo. Portare avanti quelle che risolvono il problema mirato
senza introdurre nuovi difetti gravi. Rivedere e riprovare in piccolo quelle
con esito incerto.

## 3. Eseguire il ciclo completo e scegliere i modelli

Sottoporre ai candidati gli stessi casi sui quattro strumenti. La tabella di
copertura indica per ogni combinazione di modello e strumento quante chat
erano previste e quante sono state completate. Far valutare alla cieca
scambi di tutti e quattro gli strumenti, includendo i casi dubbi e quelli
con possibili difetti gravi. La scelta di un modello per taglia considera
la qualità dell’interazione valutata dalle persone, i difetti gravi
confermati, l’affidabilità e i tempi di risposta.

La rosa di partenza è **Gemma 4 E4B** per la fascia piccola, **Gemma 4 12B**
per la media e **Qwen 3.8 27B** per la grande. Confermare i tre modelli in
base alle prove. Per il confronto con le versioni addestrate, registrare il
checkpoint e il preset di partenza di ciascuno.

## 4. Ripetere audit, modifica, prova e revisione

Il terzo giro è il primo ciclo di revisione. Nei cicli successivi riprendere i
problemi emersi, provare le correzioni in piccolo e verificare con una
revisione umana se i risultati tengono anche sugli altri scambi dei quattro
percorsi. Per ogni ciclo registrare casi, risultati, valutazioni e
decisione sulle modifiche.

In parallelo, raccogliere un **corpus comune** per i tre modelli. Ogni esempio
include strumento, passo, lingua, profilo sintetico quando previsto, contesto
necessario, messaggio della persona e risposta ideale. Partire dalle
[bozze QSA](../../training_datasets/qsa/qsa_training_examples_part_001.pending.json)
e ampliare la copertura con le revisioni dei quattro percorsi. Per
l’addestramento esportare gli esempi che una persona ha approvato o
corretto, conservando lo stato della revisione e la provenienza. I guasti di
piattaforma alimentano le prove tecniche. Le eventuali chat di prova degli
utenti restano separate dalle simulazioni e vengono anonimizzate prima della
valutazione.

## 5. Fare il fine-tuning e verificare il miglioramento

Avviare il fine-tuning **dopo più cicli di revisione**, quando i miglioramenti
reggono sui quattro strumenti e il corpus comune è stato revisionato. Per la
verifica tenere da parte conversazioni intere e tutte le loro varianti prima
di esportare il corpus di addestramento.

Confrontare ciascun modello addestrato con la propria versione di partenza
sulle stesse conversazioni riservate. La **valutazione umana finale**, alla
cieca, verifica che il comportamento migliori nei casi mirati e che la
qualità tenga negli altri percorsi. Affiancare le misure di affidabilità e
latenza. Quando il risultato sui quattro strumenti è soddisfacente,
scegliere **un solo altro strumento** con cui estendere il ciclo.
