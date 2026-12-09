# Qualità pedagogica delle risposte (2026-12-07)

**Domanda.** Il giudice automatico misura bene i controlli nuovi della [griglia v3](../../griglia-valutazione-v3.md)? Prima di usarli in classifica li confrontiamo con il giudizio di chi conosce il metodo: il responsabile della ricerca e i tutor.

**Cosa fanno i valutatori.** Pagina Ricerca → Valutazioni, prova «Qualità pedagogica delle risposte»: 30 risposte dai passi di lettura del profilo, con il profilo sintetico dello studente simulato (punteggio, fascia, fattori da leggere al contrario), il turno precedente del counselor e il messaggio dello studente. Per ogni controllo: no, in parte, sì, oppure «non pertinente». Controlli: A2 verso, A3 significato, B1 specchio, B2 ipotesi, B3 esperienza, B4 metacognizione, C3 percorso, D5 personalizzazione.

**Campione** (`scripts/pedagogy_check_task.py`, seme 11): risposte integre (nessun difetto bloccante), distribuite a turno tra le varianti dei modelli, senza chat gemelle né variante «lettura». Modello e personaggio simulato non sono mostrati.

**File.** `valutazione.json` (la prova), `casi.json` (modello, chat, turno di ogni caso).

**Analisi prevista.** Per ogni controllo: accordo tra valutatori e accordo tra persone e giudice (quando il giudice v3 sarà calcolato). Accordo basso: il controllo si riformula o si toglie.

**Esito.** In attesa dei voti.
