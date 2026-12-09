# Nuove domande per la lettura del messaggio — 2026-12-06

**Domanda.** Dai test della notte emergono situazioni che la lettura del messaggio (PR #1137) non gestisce? Si possono aggiungere domande al decision model che migliorino la risposta?

**Dove guardare.** 121 risposte di gemma4:12b con lettura. Problemi rimasti: oltre 900 caratteri 102/121, «non è X, ma Y» 42/121, lode ≥ 1,5 14/121, ascolto < 1,5 11/121, autonomia < 1,5 4/121.

**Controllo nel database dei test** (184 letture registrate). Lo studente frettoloso è già riconosciuto (rifiuto 13/15, `move_on` alto): il bot spiega lo stesso perché i passi servono, quindi manca l'istruzione giusta, non il riconoscimento. La richiesta di fare un esercizio di materia viene letta come rifiuto + consigli e il bot risponde con una predica sul suo ruolo. Il 43% dei turni ha già 3 istruzioni (il massimo).

**Prova.** Quattro domande nuove a tev1:4b-q4_K_M su 169 messaggi diversi degli studenti simulati (`risposte-decision-model.json`, script `prova.py`; `readings.jsonl` era l'esportazione dei log di lettura del DB dei test).

| Domanda | Sì (p ≥ 0,5) | Esito |
|---|---|---|
| Ha fretta? (saltare, «quanto manca?») | 22/169 | Corretta sui casi più sicuri → scelta |
| Chiede un esercizio di materia? | 19/169 | Corretta sui casi più sicuri → scelta |
| Racconta un progresso? (due versioni) | 17 e 13/169 | Quasi tutti falsi positivi («mi sento sollevata», «mi fa male il 3/9») → scartata |
| Disagio riscritto (esclusi sentimenti positivi) | 99 contro 83 | Peggiore della domanda attuale (perde «voglio mollare») → scartata |

**Decisione dell'utente.** Aggiungere «Ha fretta?» e «Chiede un esercizio?»; quando scattano insieme a «rifiuta» e «chiede consigli» le sostituiscono (il numero di istruzioni non cresce). Le lodi si gestiscono con il controllo del testo, non con la lettura.
