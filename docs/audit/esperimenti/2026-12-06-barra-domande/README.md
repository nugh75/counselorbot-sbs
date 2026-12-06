# Domande della barra laterale scelte dal decision model — 2026-12-06

**Idea dell'utente.** Le domande suggerite nella barra laterale sono fisse per passo (5-6, di cui spesso 2-3 inizi di frase). Molte non servono più: il bot ha già risposto, lo studente le ha già fatte, non c'entrano con il profilo. Un decision model può decidere quali lasciare e in che ordine. Vale per tutti gli studenti, non solo per i counselor locali (decisione dell'utente: cambia l'interfaccia, non la risposta, e il decision model gira in locale).

**Dati.** `domande-suggerite-it.json`: le 427 domande attive in italiano (125 inizi di frase, che restano sempre).

**Prova 1 (12 passi, 6 chat).** Domanda unica «è ancora utile?»: probabilità tutte tra 0,2 e 0,5, non separa nulla → scartata (come i giudizi composti nella taratura). Script `spike_sidebar.py`.

**Prova 2 (stessi 12 passi).** Due domande strette e una scelta (`prova-12-passi.json`, script `spike_sidebar2.py`):
- «il bot ha già risposto?» (d1): sensata, per esempio 0,65 su «Come si leggono questi punteggi?» dopo che il bot li ha spiegati;
- «lo studente l'ha già chiesta?» (tev1:4b): sensata, 0,57 sulla stessa domanda quando lo studente aveva chiesto «cosa significano S1, S2… perché 3/9?»;
- «quale vorrebbe fare adesso?» (scelta, tev1:4b): ordine sensato; effetto posizione in 4 casi su 12, quindi si chiede nei due ordini e si fa la media.

Limite: esclusi gli inizi di frase restano 3 domande per passo; con «almeno 2 visibili» il guadagno è soprattutto l'ordine.

**Regola proposta.** Nascondere se «già risposta» ≥ 0,6 o «già chiesta» ≥ 0,55; ordinare con la scelta nei due ordini; inizi di frase sempre in fondo; almeno 2 domande; se il decision model non risponde, barra com'è oggi.

**Taratura (aperta).** 40 casi da 7 strumenti, 125 domande (`taratura-40-casi.json`). I due decision model sono già stati eseguiti (`taratura-40-casi-decision-model.json`, script `run_calib_sidebar.py`; tempo mediano per caso 0,27 s d1, 0,38 s tev1). I valutatori segnano le loro scelte nella pagina `pagina-valutazione.html` (pubblicata come artifact privato, ogni valutatore vede solo le proprie scelte); l'esportazione delle scelte, con identificativi anonimi, va in questa cartella.
