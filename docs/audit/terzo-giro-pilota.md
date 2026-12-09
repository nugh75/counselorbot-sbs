# Terzo giro di CounselorBot — risultati del pilota

Il pilota del 9 dicembre 2026 ha completato **16 mini-chat mirate** e 76 turni
del counselor. Ha confrontato le stesse richieste su QSA, QPCC, Savickas e
Pensare al futuro, prima e dopo le correzioni, con Gemma 4 E4B e Gemma 4 12B.
Gli scambi sono sintetici e provengono da un ambiente isolato con i passi
del sito di test.

Il ciclo completo di 48 simulazioni resta in attesa. La valutazione alla
cieca propone otto coppie di risposte. Aprire **Pilota del terzo giro ·
Valutazione alla cieca** nell’elenco delle prove.
[Ricerca → Valutazioni](https://counselorbot-test.ai4educ.org/ricerca/valutazioni)

| Verifica | Esito |
| --- | --- |
| Pausa esplicita | Dopo la correzione, entrambi i modelli ricevono una chiusura breve dal codice. Il passo rimane aperto. |
| Richiesta di sola sintesi | La versione corretta rimuove il segnale di avanzamento nei casi provati. Le risposte contengono ancora domande di rilancio. |
| Pensare al futuro | Nella versione corretta, quattro risposte al passo delle visioni risultano incomplete e non consegnano schede. |
| Salvataggio dell’obiettivo | Il controllo API parte con zero obiettivi e ne trova uno solo dopo la richiesta esplicita di salvataggio, in entrambe le versioni e con entrambi i modelli. |
| Errori HTTP 502 | Nessuno nei 76 turni. La prova breve non ha riprodotto i guasti storici del secondo giro. |

La coda completa copre i quattro strumenti con tre modelli e quattro stili
di risposta. Il passaggio al giro completo richiede che le schede delle
visioni tornino leggibili, che i casi mirati superino le verifiche di
interazione e che la valutazione umana confermi l’esito.
