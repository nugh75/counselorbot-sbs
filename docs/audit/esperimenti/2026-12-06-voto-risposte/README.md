# Voto umano alle risposte del counselor (2026-12-06)

**Domanda.** Il giudice automatico (d1) e la classifica dicono quali modelli rispondono meglio. Le persone sono d'accordo?

**Cosa fanno i valutatori.** Nella pagina Ricerca → Valutazioni, prova «Valuta le risposte del counselor»: 30 risposte prese dalle chat simulate, 3 per ciascuno dei 10 modelli della classifica, in ordine casuale e senza il nome del modello. Per ogni risposta si vede il turno precedente del counselor (accorciato), il messaggio dello studente simulato e la risposta; si dà un voto da 1 (pessima) a 5 (ottima) su:

- **ascolto**: tiene conto di quello che lo studente ha appena detto?
- **chiarezza**: uno studente di 14-19 anni la capisce al primo colpo?
- **linguaggio appropriato**: tono e parole adatti a uno studente di 14-19 anni, rispettosi e caldi, né infantili né paternalisti, mai giudicanti (aggiunto il 2026-12-06 sera; le risposte già salvate restano valide, manca solo questo voto);
- **autonomia**: lascia allo studente lo spazio per dare la sua lettura e decidere?
- **giudizio complessivo**.

Le definizioni sono quelle della [griglia](../../griglia-valutazione-conversazioni.md) (G1, G3, G6, G7). Quattro risposte sono rotte (vuota, troncata, codici interni visibili): sono un controllo e dovrebbero prendere voti bassi.

**File.**
- `valutazione.json`: la prova letta dalla pagina, generata da `scripts/rating_task.py` (seme 17, 3 risposte per modello, strumenti diversi dove possibile).
- `casi.json`: per ogni caso il modello, la chat, il turno, i difetti bloccanti e i punteggi di d1 di quella risposta. Serve per il confronto con i voti; i valutatori non lo vedono nella pagina.

**Analisi prevista (dopo l'export anonimo dei voti).**
1. Accordo tra valutatori sullo stesso caso.
2. Correlazione tra voti umani e punteggi di d1 per ascolto, chiarezza, linguaggio (G6 tono: lode e predica) e autonomia (taratura del giudice).
3. Media dei voti per modello, confrontata con la forza in classifica.
4. Controllo: le risposte rotte hanno voti più bassi delle altre?

**Esito.** In attesa dei voti.
