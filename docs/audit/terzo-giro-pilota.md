# Terzo giro di CounselorBot — risultati del pilota

Il pilota del 9 dicembre 2026 ha completato **16 mini-chat mirate** e 76 turni
del counselor. Ha confrontato le stesse richieste su QSA, QPCC, Savickas e
Pensare al futuro, prima e dopo le correzioni della [PR #1151](https://github.com/nugh75/counselorbot-sbs/pull/1151)
e della [PR #1152](https://github.com/nugh75/counselorbot-sbs/pull/1152), con
Gemma 4 E4B e Gemma 4 12B. Gli scambi sono sintetici e provengono da un
ambiente isolato con i passi del sito di test.

Il ciclo completo di 48 simulazioni (`queue.json`) resta in attesa. La
valutazione alla cieca propone otto coppie di risposte aggiornate con le schede
di *Pensare al futuro*. Aprire **Pilota del terzo giro · Valutazione alla cieca**
nell’elenco delle prove:
[Ricerca → Valutazioni](https://counselorbot-test.ai4educ.org/ricerca/valutazioni)

| Verifica | Esito |
| --- | --- |
| Pausa esplicita | Dopo la correzione, entrambi i modelli ricevono una chiusura breve dal codice (`Restiamo qui.`) senza `AVANZA_STEP`. Il passo rimane aperto. |
| Richiesta di sola sintesi | La versione corretta rimuove `AVANZA_STEP` nei casi provati su QSA e QPCC. Le risposte contengono ancora domande di rilancio. |
| Pensare al futuro | Il primo giro del pilota aveva esposto 4 risposte incomplete su `futuro-scenari` (0 schede) e varianti `futuro_scenari` a tag/fence. Dopo la correzione della PR #1152, tutti e 4 i turni `futuro-scenari` risultano completi e consegnano **3 schede ciascuno** su entrambi i modelli, senza residui grezzi visibili; 1 apertura su `futuro-passo` (Gemma 4 12B) resta `incomplete: True`. |
| Salvataggio dell’obiettivo | Il controllo API parte con zero obiettivi (`200`, `0`) e ne trova uno solo dopo la richiesta esplicita di salvataggio (`201`, `1`), in entrambe le versioni e con entrambi i modelli. |
| Errori HTTP 502 | Nessuno nei 76 turni. La prova breve non ha riprodotto i guasti storici del secondo giro. |

La coda completa copre i quattro strumenti con tre modelli (Gemma 4 E4B,
Gemma 4 12B e Qwen 3.8 27B) e quattro stili di risposta. Il passaggio al giro
completo è subordinato al completamento della valutazione umana alla cieca su
queste otto coppie e all’integrazione di PR #1151 e PR #1152 nell’istanza di
test (`deploy/test-env-branches.txt`).
