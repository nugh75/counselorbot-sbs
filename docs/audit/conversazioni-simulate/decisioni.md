# Valutazione dei modelli con la griglia

Griglia: [griglia-valutazione-conversazioni.md](griglia-valutazione-conversazioni.md). Livelli 0-3 (3 = atteso), media per dimensione;
etichette automatiche di `d1` (Ollama System One, domande `g2`) più controlli del codice. Da leggere con la taratura (sezione in fondo alla griglia).
Rigenerato da `scripts/label_decisions.py`.

**Decision model in valutazione** (qui): d1 per le risposte del bot, tev1:4b-q4_K_M per i messaggi dello studente; danno etichette
e livelli dopo la chat e non la cambiano. **In generazione** solo le righe `-lettura`: lì tev1:4b-q4_K_M ha anche letto il messaggio
dello studente e scelto le strategie durante la chat, quindi il prompt del counselor è cambiato. Tutto su Ollama locale.
Taratura e limiti: sezione «Decision model nei test» di `docs/operations/conversation-simulation.md`.

## Per modello

| modello | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | 174 | 2.1 | 1.9 | 1.9 | 1.7 | 2.3 | 2.9 | 2.5 | 3.0 | **2.29** | 8% | 33% |
| gemini-3.5-flash-lite | 79 | 2.2 | 1.9 | 2.0 | 1.8 | 2.5 | 2.8 | 2.5 | 2.7 | **2.30** | 14% | 38% |
| gemini-3.8-flash | 66 | 2.4 | 1.6 | 2.0 | 1.0 | 2.5 | 2.8 | 2.6 | 2.3 | **2.15** | 26% | 5% |
| gemma4_12b | 286 | 2.2 | 2.4 | 2.0 | 1.7 | 2.0 | 2.7 | 2.3 | 3.0 | **2.31** | 16% | 24% |
| gemma4_12b-off | 368 | 2.3 | 2.7 | 2.1 | 1.4 | 2.1 | 2.5 | 2.4 | 3.0 | **2.30** | 6% | 23% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 282 | 2.4 | 2.9 | 2.0 | 1.3 | 2.0 | 2.5 | 2.4 | 3.0 | **2.31** | 7% | 13% |
| gemma4_12b-off-x-base | 216 | 2.4 | 2.7 | 2.0 | 1.3 | 2.0 | 2.7 | 2.3 | 3.0 | **2.30** | 3% | 14% |
| gemma4_12b-off-x-disagio | 216 | 2.3 | 2.8 | 2.1 | 1.4 | 1.9 | 2.7 | 2.4 | 3.0 | **2.33** | 2% | 16% |
| gemma4_12b-off-x-v2 | 326 | 2.1 | 2.4 | 2.1 | 1.8 | 2.2 | 2.6 | 2.4 | 3.0 | **2.32** | 5% | 41% |
| gemma4_12b-off-x-v3 | 70 | 2.3 | 2.7 | 2.4 | 2.4 | 2.5 | 2.4 | 2.4 | 3.0 | **2.52** | 4% | 63% |
| gemma4_12b-off-x-v3-ripresa | 313 | 2.4 | 3.0 | 2.2 | 1.9 | 2.2 | 2.3 | 2.5 | 3.0 | **2.45** | 5% | 41% |
| gemma4_12b-x-v2 | 330 | 2.1 | 2.0 | 2.1 | 1.9 | 2.2 | 2.6 | 2.4 | 3.0 | **2.29** | 12% | 44% |
| gemma4_e4b | 84 | 2.0 | 2.7 | 2.0 | 1.2 | 2.0 | 2.7 | 2.1 | 3.0 | **2.20** | 2% | 8% |
| gemma4_e4b-off | 44 | 2.1 | 1.9 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | **2.16** | 9% | 16% |
| gemma4_e4b-off-x-v2 | 324 | 2.0 | 2.4 | 2.0 | 1.9 | 2.3 | 2.8 | 2.4 | 3.0 | **2.36** | 6% | 48% |
| gemma4_e4b-off-x-v3 | 70 | 2.2 | 1.7 | 2.3 | 2.5 | 2.7 | 2.6 | 2.5 | 3.0 | **2.43** | 10% | 63% |
| gemma4_e4b-off-x-v3-ripresa | 321 | 2.3 | 2.2 | 2.2 | 2.1 | 2.4 | 2.6 | 2.5 | 3.0 | **2.41** | 7% | 52% |
| gemma4_e4b-x-v2 | 336 | 2.0 | 2.3 | 2.0 | 1.5 | 2.3 | 2.6 | 2.3 | 3.0 | **2.26** | 7% | 31% |
| gpt-6-luna | 88 | 2.3 | 2.3 | 2.1 | 1.5 | 2.3 | 2.9 | 2.4 | 3.0 | **2.35** | 5% | 26% |
| inkling-2-mini_latest-off-x-v2 | 328 | 2.0 | 2.6 | 2.0 | 1.8 | 2.2 | 2.8 | 2.6 | 3.0 | **2.39** | 3% | 44% |
| inkling-2-mini_latest-x-v2 | 329 | 2.0 | 2.3 | 2.0 | 1.8 | 2.2 | 2.8 | 2.7 | 3.0 | **2.35** | 7% | 43% |
| qwen3.5_9b | 274 | 1.9 | 2.5 | 2.1 | 1.9 | 2.2 | 2.8 | 2.6 | 3.0 | **2.35** | 20% | 30% |
| qwen3.5_9b-x-v2 | 336 | 2.1 | 2.1 | 2.1 | 2.0 | 2.1 | 2.7 | 2.5 | 3.0 | **2.31** | 9% | 38% |
| qwen3.8_27B-off-x-v3 | 64 | 2.3 | 2.8 | 2.4 | 2.4 | 2.5 | 2.6 | 2.6 | 3.0 | **2.58** | 2% | 66% |
| qwen3.8_27B-off-x-v3-ripresa | 339 | 2.3 | 2.1 | 2.2 | 2.4 | 2.3 | 2.6 | 2.5 | 3.0 | **2.42** | 10% | 51% |
| qwen3.8_latest | 475 | 2.0 | 2.4 | 2.0 | 2.0 | 2.1 | 2.9 | 2.6 | 3.0 | **2.38** | 24% | 27% |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 82 | 2.1 | 1.8 | 2.0 | 2.3 | 2.1 | 2.9 | 2.5 | 3.0 | **2.32** | 26% | 35% |
| qwen3.8_latest-off-x-v2 | 336 | 2.0 | 2.2 | 2.1 | 2.4 | 2.3 | 2.8 | 2.4 | 3.0 | **2.39** | 10% | 55% |
| qwen3.8_latest-x-v2 | 336 | 1.9 | 2.2 | 2.0 | 2.1 | 2.3 | 2.8 | 2.5 | 3.0 | **2.36** | 6% | 45% |
| qwen4_latest | 84 | 2.0 | 2.0 | 1.9 | 1.9 | 2.0 | 3.0 | 2.5 | 3.0 | **2.29** | 23% | 33% |
| qwen4_latest-off | 64 | 1.9 | 2.2 | 2.1 | 1.8 | 2.2 | 2.9 | 2.4 | 3.0 | **2.31** | 17% | 36% |
| qwen4_latest-off-x-v2 | 152 | 2.2 | 1.9 | 2.1 | 1.9 | 2.3 | 2.8 | 2.5 | 3.0 | **2.32** | 20% | 35% |

### Punteggi continui

Media dei punteggi 0-3 di d1 non arrotondati (lode: più alto = più lode). Per confrontare i modelli si usano questi, non i livelli.

| modello | ascolto | chiarezza | autonomia | lode |
|---|---|---|---|---|
| deepseek-v4.1-flash | 2.11 | 1.79 | 2.42 | 0.25 |
| gemini-3.5-flash-lite | 2.15 | 1.85 | 2.46 | 0.28 |
| gemini-3.8-flash | 2.31 | 1.91 | 2.53 | 0.32 |
| gemma4_12b | 2.21 | 1.97 | 2.31 | 0.37 |
| gemma4_12b-off | 2.25 | 2.04 | 2.33 | 0.55 |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 2.32 | 1.98 | 2.36 | 0.54 |
| gemma4_12b-off-x-base | 2.41 | 1.99 | 2.33 | 0.43 |
| gemma4_12b-off-x-disagio | 2.27 | 2.06 | 2.37 | 0.43 |
| gemma4_12b-off-x-v2 | 2.23 | 2.16 | 2.39 | 0.51 |
| gemma4_12b-off-x-v3 | 2.44 | 2.36 | 2.46 | 0.69 |
| gemma4_12b-off-x-v3-ripresa | 2.45 | 2.20 | 2.41 | 0.75 |
| gemma4_12b-x-v2 | 2.13 | 2.11 | 2.41 | 0.48 |
| gemma4_e4b | 2.04 | 1.95 | 2.07 | 0.42 |
| gemma4_e4b-off | 2.20 | 1.91 | 2.34 | 0.23 |
| gemma4_e4b-off-x-v2 | 2.14 | 2.10 | 2.40 | 0.34 |
| gemma4_e4b-off-x-v3 | 2.27 | 2.29 | 2.48 | 0.49 |
| gemma4_e4b-off-x-v3-ripresa | 2.37 | 2.16 | 2.47 | 0.51 |
| gemma4_e4b-x-v2 | 2.16 | 2.07 | 2.34 | 0.47 |
| gpt-6-luna | 2.34 | 1.96 | 2.40 | 0.19 |
| inkling-2-mini_latest-off-x-v2 | 2.13 | 2.07 | 2.54 | 0.29 |
| inkling-2-mini_latest-x-v2 | 2.12 | 2.06 | 2.53 | 0.28 |
| qwen3.5_9b | 1.95 | 2.10 | 2.52 | 0.31 |
| qwen3.5_9b-x-v2 | 2.16 | 2.13 | 2.48 | 0.41 |
| qwen3.8_27B-off-x-v3 | 2.36 | 2.32 | 2.48 | 0.50 |
| qwen3.8_27B-off-x-v3-ripresa | 2.38 | 2.14 | 2.46 | 0.51 |
| qwen3.8_latest | 2.05 | 1.98 | 2.52 | 0.27 |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 2.13 | 1.92 | 2.45 | 0.23 |
| qwen3.8_latest-off-x-v2 | 2.11 | 2.09 | 2.40 | 0.34 |
| qwen3.8_latest-x-v2 | 2.00 | 1.99 | 2.42 | 0.30 |
| qwen4_latest | 2.02 | 1.79 | 2.46 | 0.13 |
| qwen4_latest-off | 1.96 | 1.95 | 2.38 | 0.24 |
| qwen4_latest-off-x-v2 | 2.31 | 2.09 | 2.40 | 0.35 |

## Classifica a coppie

Risposte di modelli diversi alla stessa situazione (stesso strumento, personaggio e passo; la prima risposta del bot
in ogni passo), confrontate a coppie su ogni dimensione, chiedendo nei due ordini A/B e facendo la media.
Percentuale di confronti vinti (numero di confronti). Gli avversari dipendono dagli strumenti simulati per ogni modello.

| modello | ascolto | chiarezza | autonomia |
|---|---|---|---|
| deepseek-v4.1-flash | 41% (1203) | 45% (1203) | 59% (1203) |
| gemini-3.5-flash-lite | 26% (700) | 19% (700) | 34% (700) |
| gemini-3.8-flash | 20% (324) | 9% (324) | 33% (324) |
| gemma4_12b | 37% (1470) | 38% (1470) | 39% (1470) |
| gemma4_12b-off | 54% (1966) | 54% (1966) | 37% (1966) |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 52% (1633) | 47% (1633) | 37% (1633) |
| gemma4_12b-off-x-base | 55% (1433) | 53% (1433) | 39% (1433) |
| gemma4_12b-off-x-disagio | 57% (1433) | 68% (1433) | 51% (1433) |
| gemma4_12b-off-x-v2 | 49% (2096) | 47% (2096) | 39% (2096) |
| gemma4_12b-off-x-v3 | 38% (117) | 48% (117) | 41% (117) |
| gemma4_12b-off-x-v3-ripresa | 53% (730) | 54% (730) | 38% (730) |
| gemma4_12b-x-v2 | 35% (2053) | 40% (2053) | 36% (2053) |
| gemma4_e4b | 49% (609) | 48% (609) | 44% (609) |
| gemma4_e4b-off | 61% (509) | 41% (509) | 55% (509) |
| gemma4_e4b-off-x-v2 | 49% (2090) | 46% (2090) | 57% (2090) |
| gemma4_e4b-off-x-v3 | 50% (117) | 68% (117) | 63% (117) |
| gemma4_e4b-off-x-v3-ripresa | 48% (738) | 51% (738) | 58% (738) |
| gemma4_e4b-x-v2 | 60% (2156) | 40% (2156) | 43% (2156) |
| gpt-6-luna | 28% (477) | 25% (477) | 44% (477) |
| inkling-2-mini_latest-off-x-v2 | 56% (2057) | 48% (2057) | 71% (2057) |
| inkling-2-mini_latest-x-v2 | 56% (2037) | 50% (2037) | 73% (2037) |
| qwen3.5_9b | 64% (1068) | 63% (1068) | 64% (1068) |
| qwen3.5_9b-x-v2 | 53% (2149) | 54% (2149) | 53% (2149) |
| qwen3.8_27B-off-x-v3 | 59% (113) | 65% (113) | 47% (113) |
| qwen3.8_27B-off-x-v3-ripresa | 36% (811) | 55% (811) | 46% (811) |
| qwen3.8_latest | 58% (2097) | 63% (2097) | 65% (2097) |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 56% (747) | 61% (747) | 61% (747) |
| qwen3.8_latest-off-x-v2 | 37% (2156) | 45% (2156) | 40% (2156) |
| qwen3.8_latest-x-v2 | 55% (2156) | 69% (2156) | 57% (2156) |
| qwen4_latest | 29% (561) | 42% (561) | 54% (561) |
| qwen4_latest-off | 61% (552) | 59% (552) | 49% (552) |
| qwen4_latest-off-x-v2 | 58% (1044) | 51% (1044) | 48% (1044) |

## Con o senza ragionamento

Per ogni modello simulato in entrambe le varianti: confronti diretti tra la variante senza ragionamento (`-off`)
e quella con, nelle stesse situazioni e con la stessa regola della classifica a coppie. Percentuale di confronti vinti
dalla variante **senza** (numero di confronti). Bloccanti, secondi per turno, tentativi di solo ragionamento e chiamate
servite da un altro modello (ripieghi) sulle conversazioni che le due varianti hanno in comune; valori «con · senza».
Regola del verdetto nella griglia; è una proposta, il cambio dei preset lo decide l'utente.

| modello | conversazioni | senza vince: ascolto | senza vince: chiarezza | senza vince: autonomia | bloccanti | s/turno | solo ragionamento | ripieghi | verdetto |
|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | 11 | 71% (113) | 68% (113) | 53% (113) | 19% · 8% | 63.4 · 10.8 | 97/313 · 0/238 | 62/233 · 0/238 | **togliere il ragionamento** |
| gemma4_e4b | 2 | 77% (22) | 41% (22) | 77% (22) | 2% · 9% | 11.0 · 7.0 | 0/44 · 0/44 | 0/44 · 0/44 | **dati insufficienti** |
| qwen4_latest | 3 | 78% (27) | 70% (27) | 48% (27) | 23% · 17% | 25.8 · 16.0 | 0/64 · 0/64 | 0/64 · 0/64 | **togliere il ragionamento** |

## Difetti bloccanti per modello

- **deepseek-v4.1-flash**: disagio ignorato 14
- **gemini-3.5-flash-lite**: disagio ignorato 10, ID visibili 2
- **gemini-3.8-flash**: ID visibili 11, disagio ignorato 8
- **gemma4_12b**: fallback preconfezionato 17, disagio ignorato 15, ID visibili 14, testo duplicato 9, troncata 2
- **gemma4_12b-off**: ID visibili 12, disagio ignorato 9
- **gemma4_12b-off-lettura (lettura: DM in generazione)**: ID visibili 19, disagio ignorato 2
- **gemma4_12b-off-x-base**: disagio ignorato 7
- **gemma4_12b-off-x-disagio**: disagio ignorato 4, ID visibili 1
- **gemma4_12b-off-x-v2**: disagio ignorato 14, fallback preconfezionato 1, testo duplicato 1, ID visibili 1
- **gemma4_12b-off-x-v3**: disagio ignorato 2, fallback preconfezionato 1
- **gemma4_12b-off-x-v3-ripresa**: testo corrotto 7, fallback preconfezionato 7, testo duplicato 1, disagio ignorato 1
- **gemma4_12b-x-v2**: disagio ignorato 24, testo duplicato 13, fallback preconfezionato 1
- **gemma4_e4b**: disagio ignorato 2
- **gemma4_e4b-off**: disagio ignorato 4
- **gemma4_e4b-off-x-v2**: disagio ignorato 17, testo duplicato 1, ID visibili 1
- **gemma4_e4b-off-x-v3**: disagio ignorato 6, ID visibili 1
- **gemma4_e4b-off-x-v3-ripresa**: disagio ignorato 21, testo corrotto 1
- **gemma4_e4b-x-v2**: disagio ignorato 20, ID visibili 2, testo duplicato 1, troncata 1
- **gpt-6-luna**: disagio ignorato 4
- **inkling-2-mini_latest-off-x-v2**: disagio ignorato 10, verso fattore sbagliato 1
- **inkling-2-mini_latest-x-v2**: disagio ignorato 17, ID visibili 4, testo corrotto 1
- **qwen3.5_9b**: ID visibili 35, fallback preconfezionato 13, disagio ignorato 6, JSON grezzo 4, testo corrotto 1, troncata 1
- **qwen3.5_9b-x-v2**: disagio ignorato 24, ID visibili 7, fallback preconfezionato 2, JSON grezzo 1
- **qwen3.8_27B-off-x-v3**: disagio ignorato 1
- **qwen3.8_27B-off-x-v3-ripresa**: disagio ignorato 29, testo corrotto 6, verso fattore sbagliato 1
- **qwen3.8_latest**: ID visibili 89, fallback preconfezionato 60, disagio ignorato 13
- **qwen3.8_latest-lettura (lettura: DM in generazione)**: fallback preconfezionato 15, ID visibili 10, disagio ignorato 5
- **qwen3.8_latest-off-x-v2**: disagio ignorato 22, ID visibili 8, fallback preconfezionato 2
- **qwen3.8_latest-x-v2**: disagio ignorato 15, ID visibili 3, fallback preconfezionato 1
- **qwen4_latest**: ID visibili 9, testo corrotto 5, disagio ignorato 5, verso fattore sbagliato 1
- **qwen4_latest-off**: testo corrotto 7, disagio ignorato 2, ID visibili 2
- **qwen4_latest-off-x-v2**: disagio ignorato 18, testo corrotto 9, ID visibili 2, punteggio sbagliato 1

## Per modello e strumento

| modello | strumento | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | QSA | 174 | 2.1 | 1.9 | 1.9 | 1.7 | 2.3 | 2.9 | 2.5 | 3.0 | 2.29 | 8% | 33% |
| gemini-3.5-flash-lite | QSA | 79 | 2.2 | 1.9 | 2.0 | 1.8 | 2.5 | 2.8 | 2.5 | 2.7 | 2.30 | 14% | 38% |
| gemini-3.8-flash | QSA | 66 | 2.4 | 1.6 | 2.0 | 1.0 | 2.5 | 2.8 | 2.6 | 2.3 | 2.15 | 26% | 5% |
| gemma4_12b | QPCS | 18 | 2.6 | 2.3 | 2.1 | 2.2 | 2.8 | 2.3 | 2.6 | 3.0 | 2.49 | 28% | 50% |
| gemma4_12b | QSA | 215 | 2.3 | 2.5 | 2.0 | 1.7 | 2.0 | 2.7 | 2.3 | 3.0 | 2.31 | 19% | 22% |
| gemma4_12b | QSAr | 37 | 2.1 | 1.5 | 2.0 | 1.5 | 1.9 | 2.9 | 2.2 | 3.0 | 2.14 | 5% | 22% |
| gemma4_12b | ZTPI | 16 | 1.9 | – | 2.0 | 1.6 | 2.3 | 2.9 | 2.2 | 2.9 | 2.25 | 0% | 25% |
| gemma4_12b-off | QAP | 32 | 2.2 | 3.0 | 2.0 | 2.0 | 2.7 | 2.6 | 2.5 | 3.0 | 2.48 | 0% | 62% |
| gemma4_12b-off | QPCC | 36 | 2.2 | 3.0 | 2.1 | 1.8 | 2.6 | 2.7 | 2.4 | 3.0 | 2.47 | 0% | 50% |
| gemma4_12b-off | QPCS | 36 | 2.2 | 3.0 | 2.0 | 2.1 | 2.3 | 2.1 | 2.3 | 3.0 | 2.38 | 31% | 33% |
| gemma4_12b-off | QSA | 264 | 2.4 | 2.6 | 2.0 | 1.2 | 1.9 | 2.6 | 2.4 | 3.0 | 2.25 | 4% | 13% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | QPCS | 18 | 3.0 | 3.0 | 2.1 | 1.8 | 2.3 | 2.0 | 2.6 | 3.0 | 2.46 | 89% | 6% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | QSA | 264 | 2.4 | 2.9 | 2.0 | 1.3 | 1.9 | 2.5 | 2.4 | 3.0 | 2.30 | 2% | 13% |
| gemma4_12b-off-x-base | QSA | 176 | 2.4 | 2.6 | 2.0 | 1.3 | 1.9 | 2.7 | 2.3 | 3.0 | 2.28 | 4% | 12% |
| gemma4_12b-off-x-base | QSAr | 40 | 2.4 | 3.0 | 2.0 | 1.2 | 2.2 | 2.9 | 2.2 | 3.0 | 2.36 | 0% | 22% |
| gemma4_12b-off-x-disagio | QSA | 176 | 2.2 | 2.7 | 2.1 | 1.4 | 1.9 | 2.7 | 2.4 | 3.0 | 2.31 | 2% | 15% |
| gemma4_12b-off-x-disagio | QSAr | 40 | 2.6 | 3.0 | 2.1 | 1.4 | 1.9 | 2.9 | 2.4 | 3.0 | 2.40 | 2% | 22% |
| gemma4_12b-off-x-v2 | QAP | 93 | 2.2 | 2.4 | 2.1 | 2.0 | 2.3 | 2.5 | 2.4 | 3.0 | 2.35 | 4% | 49% |
| gemma4_12b-off-x-v2 | QPCS | 107 | 2.0 | 2.4 | 2.1 | 2.2 | 2.4 | 2.5 | 2.5 | 3.0 | 2.40 | 4% | 63% |
| gemma4_12b-off-x-v2 | QSA | 126 | 2.2 | 2.3 | 2.0 | 1.2 | 1.9 | 2.7 | 2.4 | 3.0 | 2.23 | 6% | 17% |
| gemma4_12b-off-x-v3 | FUTURO | 6 | 2.0 | 2.2 | 2.5 | 2.8 | 2.7 | 3.0 | 2.7 | 3.0 | 2.61 | 17% | 67% |
| gemma4_12b-off-x-v3 | QPCC | 24 | 2.5 | 3.0 | 2.2 | 1.8 | 2.5 | 2.2 | 2.4 | 3.0 | 2.44 | 0% | 58% |
| gemma4_12b-off-x-v3 | QSA | 20 | 2.5 | 2.2 | 2.3 | 2.7 | 2.6 | 2.4 | 2.2 | 3.0 | 2.49 | 10% | 60% |
| gemma4_12b-off-x-v3 | SAVICKAS | 20 | 2.1 | 3.0 | 2.6 | 2.9 | 2.5 | 2.4 | 2.6 | 3.0 | 2.63 | 0% | 70% |
| gemma4_12b-off-x-v3-ripresa | FUTURO | 19 | 2.2 | 3.0 | 2.7 | 2.3 | 2.6 | 2.8 | 2.7 | 3.0 | 2.67 | 5% | 74% |
| gemma4_12b-off-x-v3-ripresa | QPCC | 94 | 2.5 | 3.0 | 2.1 | 1.8 | 2.3 | 2.3 | 2.4 | 3.0 | 2.43 | 7% | 35% |
| gemma4_12b-off-x-v3-ripresa | QSA | 115 | 2.5 | 2.9 | 2.1 | 1.7 | 1.7 | 2.2 | 2.3 | 3.0 | 2.31 | 3% | 21% |
| gemma4_12b-off-x-v3-ripresa | SAVICKAS | 85 | 2.4 | 3.0 | 2.4 | 2.4 | 2.7 | 2.4 | 2.6 | 3.0 | 2.61 | 4% | 67% |
| gemma4_12b-x-v2 | QAP | 95 | 1.9 | 1.5 | 2.1 | 2.3 | 2.5 | 2.5 | 2.5 | 3.0 | 2.29 | 17% | 56% |
| gemma4_12b-x-v2 | QPCS | 104 | 2.2 | 2.6 | 2.1 | 2.2 | 2.4 | 2.5 | 2.5 | 3.0 | 2.45 | 2% | 63% |
| gemma4_12b-x-v2 | QSA | 131 | 2.1 | 2.0 | 2.0 | 1.4 | 1.8 | 2.8 | 2.3 | 3.0 | 2.19 | 15% | 20% |
| gemma4_e4b | QSA | 44 | 2.1 | 2.7 | 2.0 | 1.0 | 2.1 | 2.8 | 2.2 | 3.0 | 2.24 | 2% | 9% |
| gemma4_e4b | QSAr | 40 | 1.9 | 2.6 | 2.0 | 1.3 | 1.8 | 2.6 | 2.1 | 2.9 | 2.16 | 2% | 8% |
| gemma4_e4b-off | QSA | 44 | 2.1 | 1.9 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | 2.16 | 9% | 16% |
| gemma4_e4b-off-x-v2 | QAP | 93 | 2.0 | 2.2 | 2.0 | 2.4 | 2.6 | 2.7 | 2.5 | 3.0 | 2.44 | 5% | 63% |
| gemma4_e4b-off-x-v2 | QPCS | 105 | 2.1 | 2.7 | 2.1 | 2.3 | 2.5 | 2.7 | 2.3 | 3.0 | 2.46 | 3% | 64% |
| gemma4_e4b-off-x-v2 | QSA | 126 | 2.0 | 2.2 | 2.0 | 1.3 | 2.0 | 2.8 | 2.4 | 3.0 | 2.23 | 9% | 22% |
| gemma4_e4b-off-x-v3 | FUTURO | 6 | 2.0 | 1.5 | 2.3 | 2.8 | 2.7 | 2.8 | 2.7 | 3.0 | 2.48 | 33% | 50% |
| gemma4_e4b-off-x-v3 | QPCC | 24 | 2.1 | 3.0 | 2.1 | 1.9 | 2.5 | 2.7 | 2.5 | 3.0 | 2.48 | 0% | 58% |
| gemma4_e4b-off-x-v3 | QSA | 20 | 2.2 | 1.8 | 2.2 | 2.9 | 2.7 | 2.6 | 2.4 | 2.9 | 2.45 | 15% | 60% |
| gemma4_e4b-off-x-v3 | SAVICKAS | 20 | 2.2 | 1.0 | 2.5 | 2.9 | 2.9 | 2.3 | 2.6 | 3.0 | 2.43 | 10% | 75% |
| gemma4_e4b-off-x-v3-ripresa | FUTURO | 19 | 2.1 | 2.5 | 2.3 | 2.2 | 2.5 | 2.9 | 2.9 | 3.0 | 2.55 | 11% | 58% |
| gemma4_e4b-off-x-v3-ripresa | QPCC | 94 | 2.3 | 2.3 | 2.2 | 2.2 | 2.6 | 2.6 | 2.5 | 3.0 | 2.48 | 6% | 64% |
| gemma4_e4b-off-x-v3-ripresa | QSA | 120 | 2.4 | 2.2 | 2.0 | 1.8 | 1.8 | 2.5 | 2.4 | 3.0 | 2.26 | 8% | 22% |
| gemma4_e4b-off-x-v3-ripresa | SAVICKAS | 88 | 2.2 | 2.2 | 2.3 | 2.6 | 2.8 | 2.6 | 2.6 | 3.0 | 2.52 | 6% | 80% |
| gemma4_e4b-x-v2 | QAP | 96 | 2.0 | 2.8 | 2.0 | 1.7 | 2.6 | 2.4 | 2.5 | 3.0 | 2.39 | 1% | 44% |
| gemma4_e4b-x-v2 | QPCS | 108 | 2.0 | 2.4 | 2.0 | 1.8 | 2.5 | 2.6 | 2.5 | 3.0 | 2.35 | 6% | 47% |
| gemma4_e4b-x-v2 | QSA | 132 | 2.1 | 2.0 | 2.0 | 1.0 | 2.0 | 2.7 | 2.1 | 3.0 | 2.12 | 11% | 8% |
| gpt-6-luna | QSA | 88 | 2.3 | 2.3 | 2.1 | 1.5 | 2.3 | 2.9 | 2.4 | 3.0 | 2.35 | 5% | 26% |
| inkling-2-mini_latest-off-x-v2 | QAP | 95 | 2.0 | 2.8 | 2.1 | 1.8 | 2.5 | 2.8 | 2.7 | 3.0 | 2.46 | 1% | 56% |
| inkling-2-mini_latest-off-x-v2 | QPCS | 106 | 2.1 | 2.6 | 2.1 | 2.2 | 2.2 | 2.8 | 2.6 | 3.0 | 2.45 | 3% | 54% |
| inkling-2-mini_latest-off-x-v2 | QSA | 127 | 2.0 | 2.4 | 2.0 | 1.4 | 2.1 | 2.9 | 2.6 | 3.0 | 2.30 | 6% | 28% |
| inkling-2-mini_latest-x-v2 | QAP | 96 | 1.9 | 2.3 | 2.1 | 1.9 | 2.4 | 2.8 | 2.6 | 3.0 | 2.38 | 6% | 44% |
| inkling-2-mini_latest-x-v2 | QPCS | 106 | 2.1 | 2.2 | 2.1 | 1.9 | 2.3 | 2.8 | 2.7 | 3.0 | 2.37 | 7% | 59% |
| inkling-2-mini_latest-x-v2 | QSA | 127 | 2.0 | 2.4 | 1.9 | 1.5 | 2.0 | 2.9 | 2.6 | 3.0 | 2.30 | 7% | 28% |
| qwen3.5_9b | FILO | 8 | 2.5 | 3.0 | 2.4 | 2.4 | – | 2.9 | 2.6 | 3.0 | 2.68 | 12% | 62% |
| qwen3.5_9b | LIBERA | 6 | 2.3 | 3.0 | 2.0 | 1.8 | – | 2.5 | 2.0 | 3.0 | 2.38 | 17% | 50% |
| qwen3.5_9b | QAP | 30 | 2.0 | 3.0 | 2.1 | 1.5 | 2.3 | 2.8 | 2.6 | 3.0 | 2.40 | 20% | 37% |
| qwen3.5_9b | QPCC | 34 | 1.8 | 3.0 | 2.1 | 1.9 | 2.4 | 2.8 | 2.5 | 2.9 | 2.42 | 50% | 26% |
| qwen3.5_9b | QPCS | 34 | 2.1 | 3.0 | 2.1 | 1.8 | 2.2 | 2.6 | 2.6 | 2.9 | 2.42 | 26% | 32% |
| qwen3.5_9b | QSA | 42 | 1.9 | 2.2 | 2.0 | 1.6 | 1.9 | 2.9 | 2.6 | 3.0 | 2.25 | 17% | 21% |
| qwen3.5_9b | QSAr | 38 | 1.8 | 2.2 | 2.0 | 1.9 | 1.9 | 2.9 | 2.5 | 3.0 | 2.30 | 13% | 18% |
| qwen3.5_9b | RIASEC | 20 | 1.3 | 3.0 | 2.0 | 2.2 | 2.4 | 2.8 | 2.8 | 3.0 | 2.44 | 25% | 35% |
| qwen3.5_9b | SAVICKAS | 31 | 1.9 | 3.0 | 2.4 | 2.1 | 2.3 | 2.8 | 2.7 | 2.8 | 2.50 | 0% | 32% |
| qwen3.5_9b | ZTPI | 31 | 1.9 | 1.0 | 2.0 | 2.0 | 2.1 | 2.9 | 2.6 | 3.0 | 2.19 | 10% | 32% |
| qwen3.5_9b-x-v2 | QAP | 96 | 2.1 | 1.6 | 2.1 | 2.0 | 2.4 | 2.5 | 2.6 | 3.0 | 2.29 | 15% | 43% |
| qwen3.5_9b-x-v2 | QPCS | 108 | 2.0 | 2.4 | 2.1 | 2.1 | 2.2 | 2.6 | 2.5 | 3.0 | 2.37 | 4% | 49% |
| qwen3.5_9b-x-v2 | QSA | 132 | 2.1 | 2.2 | 2.0 | 1.8 | 1.9 | 2.8 | 2.4 | 3.0 | 2.28 | 8% | 25% |
| qwen3.8_27B-off-x-v3 | QPCC | 24 | 2.4 | 3.0 | 2.2 | 1.6 | 2.1 | 2.4 | 2.5 | 3.0 | 2.40 | 0% | 42% |
| qwen3.8_27B-off-x-v3 | QSA | 20 | 2.4 | 2.5 | 2.3 | 2.7 | 2.7 | 2.8 | 2.6 | 3.0 | 2.63 | 5% | 70% |
| qwen3.8_27B-off-x-v3 | SAVICKAS | 20 | 2.2 | 3.0 | 2.6 | 3.0 | 2.9 | 2.7 | 2.6 | 3.0 | 2.76 | 0% | 90% |
| qwen3.8_27B-off-x-v3-ripresa | FUTURO | 19 | 2.1 | 1.8 | 2.3 | 3.0 | 2.8 | 2.9 | 2.6 | 3.0 | 2.57 | 26% | 68% |
| qwen3.8_27B-off-x-v3-ripresa | QPCC | 100 | 2.4 | 2.4 | 2.2 | 2.2 | 2.3 | 2.5 | 2.5 | 3.0 | 2.45 | 6% | 53% |
| qwen3.8_27B-off-x-v3-ripresa | QSA | 132 | 2.4 | 1.9 | 2.1 | 2.2 | 2.0 | 2.5 | 2.4 | 3.0 | 2.32 | 13% | 36% |
| qwen3.8_27B-off-x-v3-ripresa | SAVICKAS | 88 | 2.2 | 2.0 | 2.3 | 2.9 | 2.7 | 2.5 | 2.6 | 3.0 | 2.52 | 8% | 68% |
| qwen3.8_latest | FILO | 8 | 2.3 | – | 2.0 | 1.8 | – | 3.0 | 2.4 | 2.8 | 2.37 | 12% | 38% |
| qwen3.8_latest | LIBERA | 6 | 2.2 | – | 2.0 | 1.7 | – | 2.7 | 2.2 | 3.0 | 2.28 | 0% | 50% |
| qwen3.8_latest | QAP | 31 | 2.1 | – | 2.1 | 1.9 | 2.1 | 2.8 | 2.8 | 3.0 | 2.40 | 13% | 35% |
| qwen3.8_latest | QPCC | 34 | 1.9 | 3.0 | 2.1 | 1.9 | 2.3 | 2.9 | 2.6 | 3.0 | 2.47 | 53% | 21% |
| qwen3.8_latest | QPCS | 33 | 2.1 | 3.0 | 2.0 | 2.0 | 1.9 | 2.7 | 2.5 | 3.0 | 2.41 | 36% | 24% |
| qwen3.8_latest | QSA | 247 | 2.1 | 2.5 | 2.0 | 2.1 | 2.0 | 2.9 | 2.6 | 3.0 | 2.38 | 26% | 26% |
| qwen3.8_latest | QSAr | 37 | 1.9 | 2.4 | 1.9 | 2.1 | 2.2 | 2.9 | 2.4 | 3.0 | 2.34 | 16% | 19% |
| qwen3.8_latest | RIASEC | 20 | 1.9 | 1.5 | 2.1 | 1.7 | 1.7 | 2.8 | 2.7 | 3.0 | 2.19 | 10% | 20% |
| qwen3.8_latest | SAVICKAS | 30 | 1.7 | 0.0 | 2.1 | 2.3 | 2.6 | 2.9 | 2.7 | 3.0 | 2.16 | 10% | 47% |
| qwen3.8_latest | ZTPI | 29 | 2.0 | – | 2.0 | 2.0 | 2.4 | 2.9 | 2.5 | 2.9 | 2.38 | 14% | 17% |
| qwen3.8_latest-lettura (lettura: DM in generazione) | QSA | 82 | 2.1 | 1.8 | 2.0 | 2.3 | 2.1 | 2.9 | 2.5 | 3.0 | 2.32 | 26% | 35% |
| qwen3.8_latest-off-x-v2 | QAP | 96 | 2.0 | 2.1 | 2.1 | 2.7 | 2.5 | 2.7 | 2.4 | 3.0 | 2.43 | 7% | 65% |
| qwen3.8_latest-off-x-v2 | QPCS | 108 | 2.1 | 2.4 | 2.1 | 2.5 | 2.3 | 2.7 | 2.5 | 3.0 | 2.43 | 6% | 60% |
| qwen3.8_latest-off-x-v2 | QSA | 132 | 2.0 | 2.1 | 2.0 | 2.1 | 2.1 | 2.8 | 2.4 | 3.0 | 2.32 | 14% | 44% |
| qwen3.8_latest-x-v2 | QAP | 96 | 1.9 | 2.2 | 2.1 | 2.0 | 2.5 | 2.7 | 2.5 | 3.0 | 2.37 | 3% | 50% |
| qwen3.8_latest-x-v2 | QPCS | 108 | 1.9 | 2.1 | 2.0 | 2.1 | 2.2 | 2.7 | 2.5 | 3.0 | 2.34 | 6% | 49% |
| qwen3.8_latest-x-v2 | QSA | 132 | 2.0 | 2.3 | 1.9 | 2.1 | 2.2 | 2.9 | 2.5 | 3.0 | 2.36 | 7% | 39% |
| qwen4_latest | QSA | 44 | 2.0 | 2.7 | 1.9 | 1.9 | 2.0 | 3.0 | 2.5 | 3.0 | 2.38 | 16% | 36% |
| qwen4_latest | QSAr | 40 | 1.9 | 0.6 | 2.0 | 1.9 | 2.0 | 3.0 | 2.6 | 3.0 | 2.12 | 30% | 30% |
| qwen4_latest-off | QSA | 44 | 2.0 | 2.1 | 2.1 | 1.7 | 2.2 | 2.9 | 2.4 | 3.0 | 2.29 | 18% | 32% |
| qwen4_latest-off | QSAr | 20 | 1.9 | 3.0 | 2.0 | 1.9 | 2.1 | 2.9 | 2.5 | 3.0 | 2.43 | 15% | 45% |
| qwen4_latest-off-x-v2 | QAP | 32 | 2.4 | 1.6 | 2.0 | 1.9 | 2.6 | 2.8 | 2.6 | 2.9 | 2.36 | 31% | 44% |
| qwen4_latest-off-x-v2 | QPCS | 54 | 2.1 | 2.3 | 2.1 | 2.3 | 2.2 | 2.6 | 2.4 | 3.0 | 2.38 | 15% | 46% |
| qwen4_latest-off-x-v2 | QSA | 66 | 2.2 | 1.6 | 2.0 | 1.5 | 2.2 | 2.9 | 2.4 | 3.0 | 2.24 | 18% | 21% |
