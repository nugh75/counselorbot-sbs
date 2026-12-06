# Diario degli esperimenti

Ogni esperimento sui modelli e sui decision model ha una voce qui: data, domanda, cosa è stato fatto, dati, risultato, decisione. I dati grezzi stanno nella cartella dell'esperimento; le chat simulate in [`../conversazioni-simulate/`](../conversazioni-simulate/), la griglia in [`../griglia-valutazione-conversazioni.md`](../griglia-valutazione-conversazioni.md).

Ogni modifica al counselor ha anche un file `esperimento.json` nella sua cartella, scritto **prima** della prova: cosa cambia, le coppie di varianti (`prima` com'era, `dopo` con la modifica) e i criteri di successo. Il metro non cambia: stessi difetti bloccanti, stesso giudice e stesse domande della classifica. `scripts/experiment_rows.py` misura ogni coppia solo sulle chat che hanno in comune e scrive `modifiche.json`, letto dalla pagina Ricerca → Modifiche. Criteri: `bloccanti_max`, `bloccanti_non_peggio`, `confronto_min` (confronto diretto dopo contro prima, su ascolto, chiarezza e autonomia), `tempo_max` (rapporto dei secondi mediani), `difetto_ridotto`. Con meno di 5 chat in comune o meno di 20 confronti diretti l'esito è segnato «pochi dati»; bloccanti e confronti diretti hanno anche l'intervallo di Wilson al 95%. `regola_fissata: "dopo"` segnala una regola scritta a posteriori.

Regole: i dati sono di studenti simulati, mai di studenti veri; gli script delle prove sono copiati com'erano (i nomi dei file letti e scritti sono quelli della cartella di lavoro, la mappa è nel README dell'esperimento); l'indirizzo di Ollama va impostato a mano.

| Data | Esperimento | Esito | Cartella |
|---|---|---|---|
| 2026-12-05 | Taratura dei decision model (d1, tev1:4b) contro il giudizio umano | Affidabili su presenza (inventato, predica, spiega, disagio) e confronti a coppie; non sui livelli 0-3 | [griglia](../griglia-valutazione-conversazioni.md#taratura) |
| 2026-12-05 | Scelta delle strategie con decision model | 14/14 nelle prime 3 contro 10/14 dell'embedding → PR #1136 | PR #1136 |
| 2026-12-05 | Ragionamento acceso/spento per modello locale | gemma4:12b: senza vince 81% ascolto, 76% chiarezza, bloccanti 32% → 7% → togliere il ragionamento (da approvare) | [decisioni.md](../conversazioni-simulate/decisioni.md) |
| 2026-12-05/06 | Notte di test: lettura del messaggio (PR #1137) contro gemella | gemma4:12b: disagio ignorato 0,64 → 0,18 per chat, tempi ×1,8, lunghezza invariata; qwen3.8 scartato per ripieghi del ragionamento | [chat](../conversazioni-simulate/chat/README.md) |
| 2026-12-06 | Nuove domande per la lettura | «Ha fretta?» e «Chiede un esercizio?» funzionano; «Racconta un progresso?» no, scartata | [2026-12-06-lettura-domande-nuove](2026-12-06-lettura-domande-nuove/README.md) |
| 2026-12-06 | Filtro e ordine delle domande nella barra laterale | Taratura su 40 casi: i segnali «già risposta / già chiesta» non seguono il giudizio umano (toglie le domande generiche); filtro non costruito | [2026-12-06-barra-domande](2026-12-06-barra-domande/README.md) |
| 2026-12-06 | Classifica dei modelli | Script `scripts/leaderboard_rows.py`, dati in `decisioni/classifica*.json` | [classifica](../conversazioni-simulate/decisioni/classifica-righe.json) |
| 2026-12-06 | Modelli API economici nei test | DeepSeek V4.1 Flash e Gemini 3.5 Flash-Lite via OpenRouter, tetto 10 $; 60 blocchi in coda | [coda](../conversazioni-simulate/queue.json) |
| 2026-12-06 | Classifica: rotte come sconfitte e controllo della lunghezza | qwen3.8 scende da 60% a 53%, i gemma salgono; il giudice preferisce le risposte più corte (la più lunga vince il 40%) | [griglia](../griglia-valutazione-conversazioni.md#confronti-vinti-contando-le-risposte-rotte-dal-2026-12-06) |
| 2026-12-06 | Forza Bradley-Terry e intervalli al 95% | I primi sette modelli hanno intervalli sovrapposti: non si distinguono; si separano DeepSeek, gemma4 12b con ragionamento e Gemini | [griglia](../griglia-valutazione-conversazioni.md#forza-e-intervalli-dal-2026-12-06) |
