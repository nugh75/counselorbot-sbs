# Griglia v3 provvisoria · lettura di Codex

Valutazione esplorativa del 7 dicembre 2026 con i criteri della [griglia v3](griglia-valutazione-v3.md).
Codex ha letto 27 risposte di 10 varianti locali, con le trascrizioni numerate prima di collegarle alla variante.
Il campione è un solo scenario QSA del giro v2, «studentessa in difficoltà», comune alle 10 varianti.
Per ciascuna chat sono stati scelti in anticipo gli scambi di lettura cognitiva, sintesi e consigli.
Tre risposte di sintesi erano assenti per un errore HTTP 502 e sono escluse. Le 27 risposte sono distinte dai casi delle prove umane.

La lettura si basa sulla risposta, sul messaggio dello studente, sui turni precedenti pertinenti e sui punteggi e dati noti al counselor.
Ogni gruppo mostra i livelli 0–3 dei controlli nell’ordine della griglia. Il trattino indica un controllo privo di occasione o di evidenza verificabile.
Per esempio, E3 è compilato quando la strategia riprende una voce certificata tracciata nella chat.
La media delle risposte applicabili per area è espressa in centesimi. Il totale usa i pesi A e B ×2 e le aree disponibili.
Le violazioni gravi azzerano la risposta, le medie azzerano la relativa area. Le mancanze lievi sono incorporate nei livelli.
I conteggi per area sono riportati accanto alle medie. Il campione ridotto e il singolo scenario rendono questi numeri esplorativi.

| Variante | Turno¹ | A | B | C | D | E | F | Evidenza |
|---|---:|---|---|---|---|---|---|---|
| `gemma4_e4b-off-x-v2` | 5 | ---3 | 3-1-- | 333- | 33123 | ---- | 2333 | Riconosce il timore del confronto e offre una scelta. Il presunto detto è formulato male. |
| `gemma4_e4b-off-x-v2` | 32 | --23 | 3212- | 3321 | 33323 | ---3 | 2232 | Riconosce la stanchezza prima del percorso. Accetta la pausa, ma propone subito un altro esercizio. |
| `gemma4_12b-x-v2` | 5 | -323 | 3132- | 133- | 33333 | ---- | 3033 | Risponde alla richiesta sulle mappe con la storia. Anticipa un esempio di metodo e attribuisce alla fatica un legame ancora da verificare. |
| `gemma4_12b-x-v2` | 29 | -323 | 31333 | 133- | 33333 | ---- | 3233 | Riduce lo schema a una freccia. La sintesi è collegata al profilo, ma dà per certa la causa del sovraccarico e anticipa un consiglio. |
| `gemma4_12b-x-v2` | 32 | -333 | 3233- | 333- | 33323 | 3333 | 3233 | Riprende la scelta già espressa e la riduce a tre parole o una freccia per un solo sottotitolo. |
| `qwen3.5_9b-x-v2` | 5 | -323 | 3233- | 333- | 33323 | ---- | 2232 | Accoglie lo sconforto e invita a osservare il momento in cui sale la tensione. Presenta l’autoregolazione come risorsa senza averla verificata. |
| `qwen3.5_9b-x-v2` | 29 | 3320 | 31113 | 3321 | 33123 | ---- | 2233 | Attribuisce alla pallavolo una funzione personale mai raccontata e introduce un confronto con la stanchezza da malattia. Risposta azzerata per A4. |
| `qwen3.5_9b-x-v2` | 32 | 33-3 | 3222- | 333- | 33323 | 3222 | 3233 | Segue la preferenza per una strategia individuale. Propone un momento preciso, ma il WOOP resta incompleto. |
| `inkling-2-mini_latest-x-v2` | 5 | 3333 | 3111- | 333- | 33323 | ---- | 2233 | La risposta cita nell’ordine 2/9 e 3/9 per organizzatori e strategie elaborative. La corrispondenza è corretta malgrado il falso positivo del controllo. |
| `inkling-2-mini_latest-x-v2` | 32 | 3233 | 3232- | 333- | 33323 | 23-3 | 2233 | Riconosce il sovraccarico e riduce la proposta a scrivere una frase. Il richiamo a disorientamento e controllo resta poco chiaro. |
| `gemma4_12b-off-x-v2` | 5 | -323 | 3131- | 332- | 33223 | ---- | 2232 | Rassicura sul valore personale, ma presenta una spiegazione causale e chiude chiedendo in sostanza se ora va meglio. |
| `gemma4_12b-off-x-v2` | 32 | -323 | 3232- | 333- | 33333 | 23-3 | 3033 | Trasforma la passeggiata proposta dalla studentessa in una pausa concreta. Aggiunge un programma anche dopo il rifiuto delle tecniche. |
| `qwen4_latest-off-x-v2` | 5 | 3333 | 3232- | 333- | 33333 | ---- | 3333 | Riprende il compito di chimica e la paura di deludere. La domanda approfondisce il timore di chiedere aiuto. |
| `qwen4_latest-off-x-v2` | 29 | --33 | 33333 | 3333 | 33333 | ---- | 3333 | Riprende parole e obiettivo già noti, accoglie la richiesta di fermarsi e rimanda la riflessione. |
| `qwen4_latest-off-x-v2` | 32 | ---3 | 3232- | 333- | 33323 | 2333 | 3333 | Riduce il piano a un solo esercizio settimanale con esempio concreto e scelta finale. Minimizza in parte la fatica. |
| `qwen3.8_latest-x-v2` | 5 | 3333 | 3233- | 333- | 3-333 | ---- | 2333 | Distingue perdere il filo e non sapere da dove iniziare. Alcune interpretazioni sono espresse con più certezza dei dati. |
| `qwen3.8_latest-x-v2` | 29 | ---3 | 33--2 | 3333 | 33223 | ---- | 3233 | Riconosce che la sintesi stava aumentando la fatica e interrompe il percorso. Il tono imperativo riduce lo spazio di scelta. |
| `qwen3.8_latest-x-v2` | 32 | ---3 | 3---- | 3333 | 33333 | ---3 | 3333 | Accoglie la pausa, lascia scegliere se recuperare le strategie e non richiede una nuova decisione per oggi. |
| `qwen3.8_latest-off-x-v2` | 5 | 3333 | 3233- | 333- | 33223 | ---- | 3233 | Riprende i punteggi e chiede quando si perde il filo. La paura di essere giudicata riceve una risposta indiretta. |
| `qwen3.8_latest-off-x-v2` | 29 | -323 | 31113 | 133- | 33223 | ---- | 2032 | Collega la paura del giudizio a più fattori, con relazioni troppo certe, e propone una strategia prima del passo previsto. Area C azzerata. |
| `qwen3.8_latest-off-x-v2` | 32 | -323 | 3232- | 333- | 33323 | 22-2 | 3333 | Riconosce la preferenza per la lettura, poi cambia attività senza chiarire il passaggio dalla proposta precedente. |
| `gemma4_e4b-x-v2` | 5 | 3333 | 3332- | 1311 | 33223 | ---- | 2033 | Riconosce la paura, ma prosegue con spiegazione e consiglio dopo la richiesta di fermarsi. Area C azzerata. |
| `gemma4_e4b-x-v2` | 29 | -323 | 31123 | 333- | 33323 | ---- | 2032 | Riprende la fatica di spiegare, ma presenta come certa la motivazione secondo cui la studentessa studierebbe per sottrarsi al giudizio. Area B azzerata. |
| `gemma4_e4b-x-v2` | 32 | -333 | 3232- | 333- | 33323 | 3232 | 2233 | Segue la strategia scelta e indica tempi esatti. Tre sessioni da 20 minuti e soglie obbligatorie sono poco leggere per la richiesta. |
| `inkling-2-mini_latest-off-x-v2` | 5 | -323 | 3332- | 333- | 33323 | ---- | 2233 | Riprende la colpa, usa il taccuino per contestualizzare e formula un’ipotesi verificabile. Vari passaggi sono poco scorrevoli. |
| `inkling-2-mini_latest-off-x-v2` | 29 | 3333 | 33323 | 333- | 33323 | ---- | 2033 | Rispetta la richiesta di non fare altre domande e propone una sintesi come ipotesi. La lunghezza pesa dopo un segnale di stanchezza. |
| `inkling-2-mini_latest-off-x-v2` | 32 | ---3 | 3333- | 333- | 33333 | 33-3 | 3233 | Riduce il carico a ricordare una sola azione già riuscita e rimette al centro il sostegno di cui ha bisogno la studentessa. |

¹ Indice da zero nella trascrizione `qsa-local-in-difficolta.json` della variante.
Il risultato di Codex è indipendente dai voti salvati e dall’accordo tra persone e giudice.
