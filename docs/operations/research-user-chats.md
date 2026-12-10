# Valutare le chat degli utenti nell’istanza di ricerca

Nella home di Ricerca, il selettore **Origine delle chat** apre la vista **Chat utenti anonimizzate** con accesso alle prove e ai risultati. Le prove sono visibili a docenti, ricercatori e amministratori ammessi a Ricerca. Usa estratti di prova destinati a questi valutatori e limita il contesto ai turni necessari per comprendere la risposta.

## Preparare la bozza

Sull’host del test, in una cartella privata fuori da Git, assegna permessi riservati ai file. Prepara il JSON di ingresso con uno o più scambi. Ogni caso contiene:

- `transcript` con i messaggi in ordine cronologico (`{"role":"user","content":"..."}` e `{"role":"assistant","content":"..."}`), oppure `session_id` della sessione conservata nell’istanza di ricerca. La memoria conserva uno storico limitato. Fornisci `transcript` quando ti serve un contesto più ampio.
- `turn` con l’indice da zero della risposta scelta o `-1` per l’ultima risposta. Il messaggio subito precedente deve essere dell’utente.
- `identifiers` con i nomi e le varianti da oscurare, inclusi riferimenti a persone, luoghi e istituti citati.
- `context`, facoltativo, con il minimo indispensabile di taccuino o profilo per giudicare la risposta.

La struttura di ingresso è `{"cases":[ … ]}`. Per produrre la bozza:

```sh
umask 077
docker exec -i counselorbot_test_backend python -m backend.research_user_evaluations prepare \
  < scambi-privati.json > bozza-estratti.json
```

La preparazione applica la redazione deterministica della piattaforma senza servizi esterni e scarta i messaggi successivi allo scambio. Usa identificativi casuali per prova e caso e trasferisce soltanto i testi pertinenti. Apri **tutta** la bozza, inclusi storico e contesto. Generalizza o rimuovi i dettagli indirettamente identificativi, come una classe piccola, un luogo preciso o un episodio riconoscibile. Se il giudizio richiede un dettaglio che identifica la persona, escludi il caso.

## Pubblicare la bozza riveduta

```sh
docker exec -i counselorbot_test_backend python -m backend.research_user_evaluations publish \
  < bozza-estratti.json
```

Il comando pubblica il file nel volume privato dell’istanza di ricerca, in `${SESSION_MEMORY_DIR}/.research-user-evaluations`. La prova compare nella sezione **Chat utenti anonimizzate** di Valutazioni. Per ritirarla sposta il file con l’ID restituito fuori da quella cartella. I voti esistenti diventano invisibili ai valutatori e restano nella tabella delle valutazioni finché il responsabile li rimuove secondo i tempi di conservazione del test. I file e le risposte delle prove utenti restano fuori dal diario Git e dalla taratura del giudice.

I risultati sommano soltanto i voti completati. Ogni criterio è riportato a 0 per «No», 50 per «In parte», 100 per «Sì». Si fa prima la media dei voti per estratto e poi la media degli estratti. Quando un dettaglio è stato oscurato e manca la base per decidere, il valutatore usa **Non rispondo**.
