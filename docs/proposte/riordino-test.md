# Proposta: riordino del sito test e dell'organizzazione dei test

Issue #1204 · 2026-12-11 · **solo proposta**: niente è stato modificato (codice, DB, coda, container).
Dati letti l'11 dicembre alle 07:57 dal worktree dati (`queue.json`, `esperimenti/modifiche.json`,
`.convsim/scheduled.log`) e dal codice di `main`.

## 1. In breve

Il sistema misura bene, ma **chi legge non capisce a che punto siamo e che cosa è stato deciso**.
Tre cause:

1. lo stato di un esperimento è scritto in quattro posti che non concordano;
2. il verdetto automatico esce troppo presto e con regole troppo rigide per campioni piccoli;
3. il sito mostra tutto allo stesso livello: giri, gemelle di prova, grafici e storia.

La proposta: **uno stato solo per esperimento**, **verdetto a tre esiti solo a blocchi finiti**,
**sito ordinato per domanda** («che cosa gira?», «che cosa devo decidere?», «quale modello?»),
e una **procedura scritta per portare i prompt in produzione**.

## 2. Diagnosi (con prove)

### A. Stato dell'esperimento: quattro campi, nessuno affidabile

Ogni `esperimento.json` ha `stato` (testo libero), `esito.stato`, `scheda.decisione.stato`; lo script
aggiunge `verdetto`. Esempi di oggi:

| Esperimento | `stato` (a mano) | `esito` | `verdetto` calcolato | Blocchi |
|---|---|---|---|---|
| niente-rilancio (v4) | «in misura nel giro v4» | in_prova | non_funziona | finiti (16/16) |
| sintesi-copertura (v4) | «in misura nel giro v4» | in_prova | non_funziona | finiti |
| tappe-a-scelta (v4) | «in misura nel giro v4» | in_prova | non_funziona | finiti |
| lettura-messaggio | «in prova nell'istanza di test» | archiviata | non_funziona | finiti |
| prima-il-disagio | «in attesa della taratura…» | in_prova | funziona | finiti |

Il giro v4 è chiuso da due giorni, ma quattro esperimenti risultano ancora «in misura» e senza decisione.
Nella scheda di `2026-12-11-una-domanda` il campo `dove` cita ancora «PR #1172, chiave no_follow_up»
(copiato dal v4), mentre `chiave` è `null`.

### B. Verdetto troppo presto

`change_verdict` dà «non funziona» appena **una** coppia fallisce con almeno 5 chat
(`scripts/experiment_rows.py:69` e `:257`). Oggi «Una domanda per tappa» è già «non funziona» con
20 blocchi fatti su 48 (7/16, 7/16, 6/16). Chi apre la pagina legge una bocciatura a metà misura.

### C. Criteri: soglie assolute su campioni piccoli

- **Confronto diretto ≥ 45% su tutte e tre le dimensioni**, sul valore puntuale. Con 58–68 confronti
  l'intervallo è largo circa ±12 punti (gemma4 e4b: 36%, intervallo 25–48%). Stima: una modifica
  *senza alcun effetto* (vero 50%) supera la soglia su una dimensione circa 8 volte su 10, e su tutte e
  tre fra 5 e 8 volte su 10. Quindi una modifica neutra viene bocciata da 2 a 5 volte su 10.
- **Soglie su 6–8 casi**: `hold_closing_question ≤ 10%` su 7 sintesi vuol dire «zero casi ammessi»
  (1 su 7 = 14%). `missing_stage_content ≤ 0%` su 18 casi: un solo caso boccia.
- **Soglia lontana dalla partenza**: `closing_question ≤ 20%` partendo da 73–93%. Qwen 27B scende da
  73% a 43% (−30 punti) ed è «non funziona» come gemma4 e4b (78% → 73%). Il miglioramento vero non si vede.
- **Un solo seme** (`--seed 17` in tutti i blocchi): 16 chat sono 16 situazioni, mai ripetute.
- **Coppie fermate contano a metà**: gemma4 12b nel v4 ha 4 chat su 16 (12 blocchi saltati) e resta
  «fermata»; il verdetto dell'esperimento si regge su due modelli, ma la pagina non lo dice in chiaro.

### D. Classifica: giri e prove nella stessa matrice

Il giro si ricava dal **nome della cartella**: tutto ciò che inizia per `v<numero>` è «giro»
(`scripts/leaderboard_rows.py:55`). Così nel giro v4 finiscono 18 righe: 3 modelli × 6 varianti
(`v4-base`, `v4-hold`, `v4-nofollowup`, `v4-copertura`, `v4-tappe`, `v4-sceltatappe`). Solo `v4-base` è
un confronto fra modelli; le altre sono gemelle di un esperimento e appartengono alla pagina Modifiche.
Titolo e descrizione dei giri stanno nel codice (`leaderboard_rows.py:34`): ogni giro nuovo chiede una PR.
La pagina ha circa 16 riquadri allo stesso livello (matrice, delta, griglia v3, gravità, 6 grafici,
tabella, costi, metodo: `frontend/src/app/ricerca/classifica/page.tsx`, 1164 righe).

### E. Tempi: metà del blocco non è simulazione

Dal log di stamattina: blocco avviato 07:07:49, simulazione finita 07:13:57 (6 min), blocco successivo
avviato 07:21:00. Circa **7 minuti su 13 sono dopo-lavoro**: rapporto, etichette, classifica, modifiche,
indice chat, lettore chat, commit (`scripts/convsim-scheduled.sh:163-175`), rifatti per intero a ogni blocco.

Le stime di fine sono tre e non concordano: la scheda scritta a mano dice «circa 8 ore» (fine ≈ 10:50),
la pagina Modifiche calcola 13:53 (`experiment_rows.py:244`: posizione in coda × mediana), la home ha
un suo calcolo (`ricerca/page.tsx:142`). La stima non conta le pause (produzione che usa Ollama,
graphify) né il tempo già speso dal blocco in corso.

### F. Pagina Modifiche: aggiornata a scatti

La pagina si ricarica ogni 60 s (#1193) e il blocco in corso compare subito (#1195,
`convsim-scheduled.sh:135`), ma **i numeri cambiano solo a fine blocco**, ogni 13 minuti, e la pagina
non dice «dati delle 07:56, prossimo aggiornamento verso le 08:10». Sembra ferma.

### G. Coda: piano e archivio nello stesso file

`queue.json` ha 1055 blocchi: 599 fatti, 428 saltati, 28 in attesa. Il 97% è storia. Ogni giro ha il
suo script di accodamento (`esperimenti/2026-12-09-giro-v4/accoda.py`), e il legame
esperimento ↔ blocchi passa solo dal nome della cartella. `modifiche.json` viene rigenerato a ogni
blocco ma il runner committa solo `conversazioni-simulate/` (`convsim-scheduled.sh:172`): il file
resta modificato e non committato (ultimo commit: 9 dicembre).

### H. Test → produzione: procedura assente

- `scripts/single_question_prompts.py:11` dice di lanciarlo con `docker exec … python scripts/…`,
  ma l'immagine backend non copia `scripts/` (`backend/Dockerfile:21-30`).
- `docs/operations/conversation-simulation.md` e `test-instance.md` non descrivono come un prompt
  promosso arriva in produzione, chi lo approva, come si torna indietro.
- `esito.produzione` esiste nel JSON ma è compilato a mano; il sito non mostra «in produzione dal…».

## 3. Struttura proposta del sito

Cinque voci, ordinate per domanda. Nessuna pagina nuova da zero: si spostano riquadri esistenti.

```
RICERCA
├─ Oggi            che cosa gira, quando finisce, che cosa aspetta una decisione
├─ Modifiche       ogni esperimento: problema → misura → decisione → produzione
├─ Modelli         (oggi «Classifica») quale modello, solo giri base
├─ Chat            leggere e confrontare le conversazioni
├─ Valutazioni     il lavoro dei valutatori umani
└─ Documentazione  metodo, griglia, giri vecchi (v1–v3), diario
```

### Oggi (home)

```
┌──────────────────────────────────────────────────────────────────────┐
│ IN CORSO  Giro v5 · una domanda per tappa        20 di 48 blocchi    │
│ ████████░░░░░░░░░░░░  fine fra le 13:30 e le 15:00                   │
│ Dati aggiornati alle 07:56 · prossimo aggiornamento verso le 08:10   │
├───────────────────────────────┬──────────────────────────────────────┤
│ DA DECIDERE (4)               │ ULTIME DECISIONI                     │
│ • Niente rilancio      misura │ • Nomi dei fattori  promossa  07/12  │
│   finita il 09/12             │   in produzione dal 07/12            │
│ • Sintesi senza domanda …     │ • Lettura messaggio archiviata 06/12 │
├───────────────────────────────┼──────────────────────────────────────┤
│ MODELLO DI RIFERIMENTO        │ VALUTAZIONI APERTE                   │
│ (dal giro base più recente)   │ 2 prove attendono voti               │
└───────────────────────────────┴──────────────────────────────────────┘
```

### Modifiche

```
[ In misura (1) ] [ Da decidere (4) ] [ Decise (4) ] [ Tutte ]

┌ Una domanda per tappa ─────────────────── IN MISURA · 20/48 blocchi ┐
│ Problema: i prompt chiedono una domanda a ogni turno.               │
│ Risultato provvisorio (non è un verdetto):                          │
│                    domande finali      confronto     risposte rotte │
│  gemma4 e4b        78% → 73%   =       peggio?       uguale         │
│  gemma4 12b        93% → 80%   ↓       uguale        uguale         │
│  qwen3.8 27B       73% → 43%   ↓↓      uguale        uguale         │
│ Criteri fissati il 10/12, prima della misura.   [scheda] [chat]     │
└─────────────────────────────────────────────────────────────────────┘
```

Una riga per modello, una colonna per criterio, con freccia e intervallo. La storia dei giri e il
metodo scendono in fondo, chiusi.

### Modelli (ex Classifica)

```
Giro: [ v4-base ▾ ]   Strumento: [ tutti ▾ ]

1. Tabella breve: modello · punteggio (con intervallo) · rotte · secondi
2. Un grafico: punteggio con intervalli
3. «Si distinguono davvero?»  sì / no fra i modelli, in parole
▸ Dettagli (chiusi): per strumento, dimensioni, gravità, velocità, costi
▸ Giri precedenti e modelli scartati
```

Le gemelle di prova (`v4-hold`, `v4-nofollowup`, …) **escono dalla matrice** e si leggono solo in Modifiche.

## 4. Flusso proposto di un esperimento

```
 IDEA ──► REGISTRATA ──► IN CODA ──► IN MISURA ──► MISURATA ──► DECISA ──► IN PRODUZIONE
 issue    scheda +       blocchi      il runner     tutti i      promossa    (solo se promossa)
          criteri        legati       lavora        blocchi      archiviata  data + PR
          congelati      all'id                     finiti       da ripetere
```

Regole:

1. **Uno stato solo**, calcolato: «in coda / in misura / misurata» dalla coda; «decisa» e «in produzione»
   da `esito`. I campi a mano `stato` e `scheda.decisione.stato` si tolgono.
2. **Registrazione prima della coda**: i criteri hanno data e non cambiano dopo il primo blocco. Se
   cambiano, la pagina lo scrive («criteri modificati il …»).
3. **Blocchi legati all'esperimento**: ogni blocco porta `esperimento: <id>` e `ruolo: base | gemella`.
   Il nome della cartella non decide più niente.
4. **Verdetto solo a blocchi finiti**. Prima si mostra il «risultato provvisorio», senza colore di bocciatura.
5. **Tre esiti per criterio**, letti sull'intervallo e non sul punto:
   *migliora* (intervallo tutto dal lato buono), *peggiora* (tutto dal lato cattivo), *non si distingue*.
   L'esperimento è «da ripetere con più chat» quando i criteri principali non si distinguono.
6. **Criterio principale relativo alla partenza**: «domande finali ridotte di almeno 30 punti», non «≤ 20%».
   I criteri di sicurezza (risposte rotte, disagio ignorato) restano «non peggio».
7. **Campione minimo deciso alla registrazione**: quante chat servono per vedere l'effetto atteso; se
   16 non bastano, più semi, non più modelli.
8. **La decisione è umana e va scritta** (chi legge il sito vede «da decidere» finché manca), con motivo
   in una riga.
9. **Produzione**: modifica dei prompt come file versionato (frase vecchia → frase nuova), provato in
   prova a secco su test e su produzione, applicato in produzione solo dopo l'ok esplicito dell'utente,
   con copia dei testi precedenti per tornare indietro. La data finisce in `esito.produzione`.

## 5. Interventi, in ordine di priorità

Costo: S = mezza giornata di un costruttore, M = 1–2 giorni, L = più PR.

| # | Fetta | Costo | Rischio | Che cosa cambia per chi legge |
|---|---|---|---|---|
| 1 | **Chiudere il v4 a mano**: decisione scritta per i 4 esperimenti finiti; correggere `dove` in una-domanda | S, solo dati | nessuno | spariscono i finti «in misura» |
| 2 | **Verdetto solo a blocchi finiti** + «risultato provvisorio»; stato unico calcolato | S | basso | niente bocciature a metà misura |
| 3 | **Procedura test → produzione** scritta + script dei prompt eseguibile (nell'immagine o dall'host) con prova a secco e copia di ritorno | M | **alto** (tocca la produzione: ok esplicito a ogni applicazione) | compare «in produzione dal…» |
| 4 | **Gemelle fuori dalla matrice** (campo `ruolo` nei blocchi; giri in un file dati, non nel codice) | S–M | basso | Classifica: 3 righe per giro invece di 18 |
| 5 | **Stima di fine unica**, come intervallo, con ora dei dati e del prossimo aggiornamento | S | basso | una sola ora di fine, credibile |
| 6 | **Dopo-lavoro leggero**: per blocco solo ciò che serve alla pagina; etichette, lettore chat e rapporto a fine gruppo; commit anche di `modifiche.json` | M | medio (lo scarto precoce va verificato) | giri in circa metà tempo |
| 7 | **Criteri a tre esiti** e soglie relative; campione minimo; più semi | M | medio: serve una decisione sul metodo; i verdetti vecchi vanno ricalcolati e marcati | verdetti che reggono; meno falsi «non funziona» |
| 8 | **Un comando per l'esperimento** (`nuovo`, `accoda`, `chiudi`) al posto di `accoda.py` per giro e JSON a mano; coda divisa in attiva e archivio | M | medio (formato della coda) | nessuno diretto; meno errori di copia |
| 9 | **Riordino delle pagine**: home «Oggi», Modifiche a schede per stato, Modelli snella con dettagli chiusi, giri vecchi in Documentazione | L (3 PR) | basso | il sito si legge in un minuto |

Ordine consigliato: 1 e 2 subito (il v5 finisce oggi e riceverebbe un verdetto prematuro); 3 prima di
promuovere qualsiasi prompt del v5; 4–6 insieme; 7 dopo una breve discussione sul metodo; 8 e 9 per ultimi.

## 6. Decisioni dell'utente

**Decise l'11 dicembre 2026**: l'utente ha approvato il piano e tutte e cinque le raccomandazioni qui sotto.

| # | Decisione presa |
|---|---|
| 1 | Verdetto a **tre esiti**, letti sull'intervallo, con soglie relative alla partenza |
| 2 | v4 e v5 **ricalcolati** con le regole nuove e marcati «ricalcolato»; il verdetto originale resta visibile |
| 3 | Campione più largo con **più semi** sulle stesse situazioni, non più personaggi |
| 4 | Prompt in produzione applicati dal **Timoniere**, solo dopo ok scritto dell'utente e prova a secco mostrata prima |
| 5 | La voce «Classifica» diventa **«Modelli»** |

Lavoro seguito nella milestone «Riordino del sito test e dei test» (issue madre #1204).

Le domande com'erano state poste:

1. **Metodo del verdetto** (fetta 7): va bene passare a tre esiti con intervalli e soglie relative?
   Consiglio: sì. Le soglie attuali bocciano anche modifiche neutre.
2. **Verdetti già emessi**: ricalcolare v4 e v5 con le regole nuove, marcandoli «ricalcolato»?
   Consiglio: sì, tenendo visibile il verdetto originale.
3. **Più semi o più personaggi** per allargare il campione? Consiglio: più semi sulle stesse situazioni
   (le coppie prima/dopo restano confrontabili); costo: il giro raddoppia di durata.
4. **Chi applica i prompt in produzione**: l'utente a mano con il comando pronto, o il Timoniere dopo
   un ok scritto? Consiglio: Timoniere dopo ok scritto, sempre con prova a secco mostrata prima.
5. **Nome della voce «Classifica»**: «Modelli» è più chiaro per i docenti? Consiglio: sì.

## 7. Limiti di questa proposta

- Le API del sito test rispondono 404 senza l'identità inoltrata: i dati vengono dai file che il sito
  legge (stessa fonte), non dalle pagine viste nel browser.
- Le stime sui falsi «non funziona» sono calcoli approssimati sull'ampiezza degli intervalli, non una
  simulazione.
- Le pagine Chat e Valutazioni sono state guardate solo nella struttura: non emergono problemi urgenti.
