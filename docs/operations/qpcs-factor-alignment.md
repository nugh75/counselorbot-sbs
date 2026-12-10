# Allineamento del QPCS alle sei scale ufficiali

Il QPCS di Competenze Strategiche ha 55 item e restituisce sei stanine
dirette F1–F6. Il catalogo applicativo legge il profilo ufficiale. I risultati
storici a cinque scale S1–S5 restano consultabili e richiedono un nuovo profilo
per una nuova lettura. Non esiste una conversione applicata ai punteggi.
[Presentazione](https://www.competenzestrategiche.it/mod/page/view.php?id=96) e
[interpretazione](https://www.competenzestrategiche.it/mod/page/view.php?id=114).

## Installazioni esistenti

Usare la nuova immagine del backend e la connessione al database di
destinazione. Generare il piano prima di riavviare l’applicazione sul nuovo
codice. Applicarlo solo dopo aver verificato le righe `changes` e `preserved`.

```bash
python -m backend.qpcs_alignment plan /tmp/qpcs-alignment.json
python -m backend.qpcs_alignment apply /tmp/qpcs-alignment.json
```

L’operazione è atomica. Aggiunge i fattori mancanti, riallinea il percorso di
fabbrica e le domande suggerite, mette fuori uso le voci sostitutive e aggiorna
il collegamento fra strategie di fabbrica e fattori. I prompt e le strategie
personalizzati vengono preservati. Rivedere eventuali istruzioni, domande o
strategie personalizzate ancora legate a S1–S5. Al primo avvio, il normale seed
inserisce i suggerimenti per il nuovo passo F5 se mancano.

I risultati, le risposte storiche, i log, le chat e gli snapshot restano intatti.
Verificare nel nuovo ambiente la lettura di un profilo F1–F6 e la consultazione
dello storico S1–S5. Il secondo giro di simulazioni conserva i profili con cui
è partito. Prima di un giro con questo codice, aggiornare i profili sintetici
QPCS e la sequenza dei passi, senza riciclare i vecchi valori S1–S5.

Il piano permette di ripristinare il catalogo precedente prima di tornare
all’immagine precedente. Se una riga è stata modificata dopo l’applicazione, la
procedura si ferma e richiede un nuovo controllo.

```bash
python -m backend.qpcs_alignment rollback /tmp/qpcs-alignment.json
```
