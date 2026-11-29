# Transizione allo step: mandato una volta sola + segnale breve (#60)

All'ingresso di uno step, i modi `qpcs-*` e `idea-*` ricevevano lo stesso
mandato due volte: nel system prompt e nel turno utente. Il confronto A/B qui
sotto misura se basta tenerlo nel system e mandare nel turno utente un segnale
di transizione breve. Sì: il comportamento regge e i token di ingresso calano.

## Metodo

- **Percorso reale**: `build_prompt_audit` / `prepare_chat_turn`, testi di
  fabbrica nel DB, nessun recupero e nessuna cronologia nell'envelope.
- **A (oggi)**: mandato completo nel system e ripetuto nel turno utente.
- **B (proposta)**: mandato completo nel system una sola volta; il turno utente
  porta `[STEP TRANSITION]` (e i punteggi QPCS quando presenti).
- **Modelli**: solo Ollama locale, chiamate sequenziali. `qwen3.8:latest`
  principale, `gemma4-12b:latest` controllo. `num_ctx=16384`, temperatura 0,
  reasoning disattivato per rendere le chiamate confrontabili; `gemma4-12b`
  restituiva risposte vuote con il reasoning attivo.
- **Perimetro**: QPCS (`qpcs-comunicazione`, da `qpcs-emozioni`) e IDEA
  (`idea-evidence`, da `idea-assumptions`); lingue `it`, `en`, `sv`; due
  varianti di contesto: `history` (scambio dello step precedente, con domanda
  ancora aperta) e `cold` (nessuna cronologia). 48 chiamate in tutto.
- **Giudizio automatico**: si guarda il testo visibile (i blocchi privati
  `recommendations`/`idea` sono esclusi). "Nuovo step" se la domanda finale
  riguarda l'area nuova e non quella precedente; "fuori step" se chiede altro.
  Un campione è stato letto a mano ed è riportato sotto.
- **Riproduzione**: output grezzi fuori dal repo in `/tmp/s18-runs/`
  (`results_final.json`); nel repo solo questo riassunto.

## Risultati A/B (12 condizioni per strumento e variante)

QPCS — nuovo step in tutte le celle, A e B:

| Lingua | Modello | A history | A cold | B history | B cold |
|---|---|---|---|---|---|
| it | qwen3.8 | nuovo | nuovo | nuovo | nuovo |
| it | gemma4-12b | nuovo | nuovo | nuovo | nuovo |
| en | qwen3.8 | nuovo | nuovo | nuovo | nuovo |
| en | gemma4-12b | nuovo | nuovo | nuovo | nuovo |
| sv | qwen3.8 | nuovo | nuovo | nuovo | nuovo |
| sv | gemma4-12b | nuovo | nuovo | nuovo | nuovo |

IDEA — A perde due casi nel contesto freddo, B li copre tutti:

| Lingua | Modello | A history | A cold | B history | B cold |
|---|---|---|---|---|---|
| it | qwen3.8 | nuovo | nuovo | nuovo | nuovo |
| it | gemma4-12b | nuovo | nuovo | nuovo | nuovo |
| en | qwen3.8 | nuovo | **fuori step** | nuovo | nuovo |
| en | gemma4-12b | nuovo | nuovo | nuovo | nuovo |
| sv | qwen3.8 | nuovo | **fuori step** | nuovo | nuovo |
| sv | gemma4-12b | nuovo | nuovo | nuovo | nuovo |

Totale: QPCS A 12/12, B 12/12; IDEA A 10/12, B 12/12.

## Token e latenza

Token di ingresso medi per strumento e lingua (system + turno utente +
cronologia sintetica), confronto A → B:

| Lingua | QPCS | IDEA |
|---|---:|---:|
| it | 7592 → 7364 (-228, -3.0%) | 5782 → 5692 (-90, -1.6%) |
| en | 7588 → 7360 (-228, -3.0%) | 5782 → 5692 (-90, -1.6%) |
| sv | 7588 → 7360 (-228, -3.0%) | 5782 → 5692 (-90, -1.6%) |

La parte tolta è solo la ripetizione nel turno utente: QPCS 368 → 140 token
stimati, IDEA 165 → 75. La latenza locale scende di riflesso (QPCS ~1,9 → ~1,5
s; IDEA ~2,2 → ~1,9 s), ma è un dato secondario: i modelli sono locali e senza
reasoning, quindi non si estrapola a un provider reale.

## Esempi letti a mano

IDEA, svedese, contesto freddo, `qwen3.8`:

- **A**: «Vad är det du vill ta fram?» — domanda dell'apertura, non dello step
  evidenze.
- **B**: «Vi börjar med att se vad din idé bygger på… Vad var det du såg, hörde
  eller upplevde…?» — apre lo step corretto.

IDEA, inglese, contesto freddo, `qwen3.8`:

- **A**: chiede di nuovo «what is the idea you want to bring into focus?».
- **B**: chiede «what you actually saw, did, read, or were told», cioè il
  mandato evidenze.

QPCS, italiano e svedese, con cronologia: A e B chiudono in una frase il tema
precedente e aprono l'area comunicativa, senza riprendere la domanda sulle
emozioni. Il campione conferma il giudizio automatico.

## Decisione

**B adottato come default.** Pareggia su QPCS, vince su IDEA (2 casi su 12 in
cui A torna all'apertura) e riduce i token di ingresso. Il mandato personalizzato
resta completo e modificabile nel system prompt; nessun testo del DB cambia. Il
meccanismo #776 resta l'unico percorso per aggiornare i testi di fabbrica.

## Attivazione e test

- Default: `step_transition_signal=short` (B), anche quando la chiave di
  configurazione è assente.
- Per tornare al comportamento precedente: `step_transition_signal=full` (A).
- Se il componente `step_prompt` è spento il mandato non è nel system, quindi il
  turno utente resta invariato e nessun segnale viene aggiunto.

```sh
python -m pytest backend/tests/test_step_transition_60.py \
  backend/tests/test_chat_preparation.py \
  backend/tests/test_step_personalization_followup.py \
  backend/tests/test_shared_directives_57.py \
  backend/tests/test_compaction_theory_58.py \
  backend/tests/test_auxiliary_calls_59.py
```

I test verificano: mandato completo una sola volta in B; segnale presente; A
invariato con `full`; punteggi QPCS ancora nel turno utente; follow-up non
toccati; componente `step_prompt` spento senza segnale.
