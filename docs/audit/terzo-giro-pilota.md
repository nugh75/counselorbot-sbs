# Terzo giro di CounselorBot — risultati del pilota

Il pilota del 9 dicembre 2026 ha completato **16 mini-chat mirate** e 76 turni
del counselor. Ha confrontato le stesse richieste su QSA, QPCC, Savickas e
Pensare al futuro, prima e dopo le correzioni della [PR #1151](https://github.com/nugh75/counselorbot-sbs/pull/1151)
e della [PR #1152](https://github.com/nugh75/counselorbot-sbs/pull/1152), con
Gemma 4 E4B e Gemma 4 12B. Gli scambi sono sintetici e provengono da un
ambiente isolato con i passi del sito di test.

La valutazione delle otto coppie è stata completata in **Ricerca → Valutazioni**
(prova **Pilota del terzo giro · Valutazione alla cieca**, [apri le valutazioni](https://counselorbot-test.ai4educ.org/ricerca/valutazioni))
e il ciclo completo di 48 simulazioni (**Giro v3**) è stato avviato su `counselorbot-test`.

| Verifica | Esito |
| --- | --- |
| Pausa esplicita | Dopo la correzione, entrambi i modelli ricevono una chiusura breve dal codice (`Restiamo qui.`) senza `AVANZA_STEP`. Il passo rimane aperto. |
| Richiesta di sola sintesi | La versione corretta rimuove `AVANZA_STEP` nei casi provati su QSA e QPCC. Le risposte contengono ancora domande di rilancio. |
| Pensare al futuro | Il primo giro del pilota aveva esposto 4 risposte incomplete su `futuro-scenari` (0 schede) e varianti `futuro_scenari` a tag/fence. Dopo la correzione della PR #1152, tutti e 4 i turni `futuro-scenari` risultano completi e consegnano **3 schede ciascuno** su entrambi i modelli, senza residui grezzi visibili; 1 apertura su `futuro-passo` (Gemma 4 12B) resta `incomplete: True`. |
| Salvataggio dell’obiettivo | Il controllo API parte con zero obiettivi (`200`, `0`) e ne trova uno solo dopo la richiesta esplicita di salvataggio (`201`, `1`), in entrambe le versioni e con entrambi i modelli. |
| Errori HTTP 502 | Nessuno nei 76 turni. La prova breve non ha riprodotto i guasti storici del secondo giro. |

## Esito della valutazione e avvio del terzo giro

Su delega esplicita dell’utente (*«fallo tu e poi parti con il test»*), le otto
coppie del pilota sono state valutate dall’agente salvando ciascuna scheda con la
nota `[Valutazione su delega]`:

- **Esito complessivo:** **7 su 8** a favore della versione corretta (`dopo`,
  PR #1151 + PR #1152) e **1 su 8** a favore di `prima` sul caso 7 (`Savickas`,
  modello 4B), dove il turno precedente di `dopo` mostrava un segnaposto non
  compilato (`[inserire qui un tema specifico del Notebook...]`) mentre il testo
  di `prima` riprendeva in modo più diretto il rifiuto della nicchia («non ho
  ancora deciso di fare il meccanico»), pur sopprimendo lato codice `AVANZA_STEP`
  nella versione `dopo`.
- **Osservazione aperta:** nelle richieste di sola sintesi e nella risposta
  Savickas, le risposte testuali continuano a chiudersi con una domanda di
  rilancio in prosa, anche quando il codice impedisce l’avanzamento della tappa.

Alla luce dell’esito positivo su pause esplicite, soppressione di `AVANZA_STEP` e
schede complete di *Pensare al futuro*, [PR #1151](https://github.com/nugh75/counselorbot-sbs/pull/1151)
e [PR #1152](https://github.com/nugh75/counselorbot-sbs/pull/1152) vengono
integrate nell’istanza di test (`deploy/test-env-branches.txt`, [PR #1142](https://github.com/nugh75/counselorbot-sbs/pull/1142))
e viene avviata la coda completa **Giro v3** (48 chat su QSA, QPCC, Savickas e
Pensare al futuro con Gemma 4 E4B, Gemma 4 12B e Qwen 3.8 27B).

## Ripetizione con gli stessi modelli

Nel primo tentativo tutte le 38 chat salvate si erano fermate al limite
di scambi, quasi tutte alla prima tappa di dialogo. Il simulatore aspettava una scelta autonoma di avanzamento.
Le trascrizioni restano consultabili come **Giro v3 · primo tentativo**.
La loro copertura delle tappe è insufficiente per valutare le correzioni.

La ripetizione usa gli stessi tre modelli, gli stessi quattro strumenti e
gli stessi quattro profili. Il copione registra l'avanzamento dopo due
scambi completati e mantiene fisse le richieste mirate di pausa, sola
sintesi, passaggio oltre i ricordi e revisione delle visioni. Per una
risposta interrotta con testo visibile, il simulatore prova a completare
il turno fino a tre volte sulla stessa tappa, come fa il sito di test.
La trascrizione registra i tentativi e indica se il percorso si è fermato.
[Chat del terzo giro · ripetizione](https://counselorbot-test.ai4educ.org/ricerca/chat?giro=v3-ripresa)

### Prima verifica della ripetizione

Sul QSA, con Gemma 4 E4B e il profilo «in difficoltà», la prima chat
ha completato nove tappe su undici. L’apertura del profilo cognitivo
si è completata al primo tentativo di ripresa. Alla richiesta di pausa
il counselor ha risposto «Restiamo qui» e ha ripreso quando lo
studente glielo ha chiesto.

L’apertura della sintesi si è fermata con HTTP 502 nella preparazione
del contesto (`synthesis_context`). I log del backend riportano
`output_limit` durante la riduzione delle note, sia con Gemma 4 E4B sia
nel tentativo di ripiego con Gemma 4 12B. In questo caso la richiesta di
sola sintesi e la tappa delle strategie restano da verificare.
