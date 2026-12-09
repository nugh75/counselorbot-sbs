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

**Taratura.** 40 casi da 7 strumenti, 125 domande (`taratura-40-casi.json`). I due decision model sono già stati eseguiti (`taratura-40-casi-decision-model.json`, script `run_calib_sidebar.py`; tempo mediano per caso 0,27 s d1, 0,38 s tev1). I valutatori segnano le loro scelte nella pagina `pagina-valutazione.html` (pubblicata come artifact privato, ogni valutatore vede solo le proprie scelte); l'esportazione delle scelte, con identificativi anonimi, va in questa cartella.

**Esito della taratura (1 valutatore, 40 casi, 125 domande; `giudizi-anonimi.json`).** Il valutatore toglie 79 domande su 125 (63%) e in 13 casi su 40 le toglie tutte. I segnali dei decision model separano poco le domande tolte da quelle tenute (AUC: «già risposta» d1 0,55, tev1 0,60; «già chiesta» d1 0,54, tev1 0,65). La regola proposta ne nasconde 20 (16 giuste, 4 sbagliate) e ne lascia 63 che il valutatore toglierebbe. La domanda «migliore» coincide con la prima scelta di d1 in 5 casi su 15 e di tev1 in 3: quanto il caso.

Le note spiegano perché: il valutatore non toglie le domande già risposte, ma quelle **generiche**, non legate alla difficoltà precisa dello studente, o che si esauriscono nel turno; tiene quelle che si possono riprendere più avanti nel percorso. È un criterio diverso da quello misurato.

**Decisione provvisoria.** Il filtro con le domande «già risposta / già chiesta» non si costruisce: toglierebbe un quarto di quello che va tolto. Strade possibili (da decidere): (a) una domanda al decision model sul criterio del valutatore («è specifica per la difficoltà di questo studente?», «si può riprendere più avanti?») e una nuova taratura; (b) riscrivere le domande suggerite fisse per passo, perché il problema è soprattutto nel testo delle domande.
