# Compattazione: blocco di teoria rimosso per intero (#58)

Confronto **statico prima/dopo** della compattazione dei prompt quando il
profilo del modello ha `compact=true`. Prima veniva eliminata solo
l'intestazione `[META SYSTEM PROMPT]` e il testo della teoria restava, perché
l'intestazione interna del blocco (`[PELLEREY …]`, `[… FRAME]`) veniva letta
come inizio della sezione successiva. Ora il blocco viene rimosso per intero.
Nessuna chiamata LLM.

## Metodo

- **Assemblatore**: lo stesso percorso di runtime, `prepare_chat_turn`, con i
  testi di fabbrica seminati nel DB; nessun modello, nessun recupero, nessuna
  cronologia.
- **Token**: `backend.model_context.estimate_tokens` (`ceil(byte UTF-8 / 3) + 8`),
  la stima conservativa già usata dal repo. Non è un tokenizer del modello: i
  valori servono al confronto.
- **Perimetro**: 101 turni d'ingresso (tutti gli step attivi dei 12 strumenti) ×
  6 lingue. La compattazione tocca i turni con meta di teoria: 81 per lingua.
- **Prima**: l'algoritmo su `origin/main` (rimozione fino alla prossima
  intestazione in maiuscolo, intestazione interna compresa). **Dopo**:
  `_without_background` rimuove l'intero frammento meta noto.
- **Riproduzione**: per ogni strumento, step e lingua si costruisce l'envelope,
  si applicano le due rimozioni allo stesso testo e si sommano i token del
  sistema più il messaggio corrente.

## Cosa è cambiato

`backend/model_context.py` riceve il frammento `meta` già noto dall'assemblatore
e lo elimina per intero; senza metadati (per esempio un chiamante diretto di
`fit_context`) la stessa regola si applica saltando l'intestazione che apre il
blocco. Non cambiano i confini degli altri blocchi: mandato dello step, evidenze
personali, fonti certificate, mappa/contratti JSON e contratto di turno restano.

| Prima | Dopo |
|---|---|
| Rimosso `[META SYSTEM PROMPT]`; teoria interna conservata | Rimosso l'intero blocco, intestazione interna compresa |

## Blocchi rimossi per intero

Su 81 turni con meta di teoria, per lingua:

| | Prima | Dopo |
|---|---:|---:|
| Teoria rimossa per intero | 12 | **81** |
| Teoria rimasta (solo intestazione eliminata) | 69 | **0** |

I 12 turni già corretti prima appartengono ai meta senza intestazione interna
(QSAr, parte di QSA); gli altri 69 sono i casi del bug.

## Token: somma dei turni d'ingresso per strumento (italiano)

Celle: `prima → dopo (Δ)`.

| Strumento | Prima | Dopo | Δ | Turni con meta | Residuo prima | Residuo dopo |
|---|---:|---:|---:|---:|---:|---:|
| QSA | 76988 | 73006 | -3982 | 11 | 9 | 0 |
| QSAr | 65460 | 65197 | -263 | 10 | 1 | 0 |
| ZTPI | 47940 | 45217 | -2723 | 8 | 7 | 0 |
| SAVICKAS | 51603 | 48019 | -3584 | 8 | 8 | 0 |
| QPCS | 63730 | 59914 | -3816 | 9 | 9 | 0 |
| QPCC | 67149 | 63333 | -3816 | 9 | 9 | 0 |
| QAP | 52339 | 48947 | -3392 | 8 | 8 | 0 |
| IDEA | 46701 | 46701 | 0 | 0 | 0 | 0 |
| EVENTO_STUDIO | 50528 | 46656 | -3872 | 9 | 9 | 0 |
| EVENTO_PROFESSIONALE | 50544 | 46674 | -3870 | 9 | 9 | 0 |
| OBIETTIVO_STUDIO | 38076 | 38076 | 0 | 0 | 0 | 0 |
| OBIETTIVO_DOCENZA | 38834 | 38834 | 0 | 0 | 0 | 0 |

IDEA e Obiettivo non hanno meta di teoria: restano invariati. QSAr perde poco
perché nove dei suoi dieci meta non hanno intestazione interna e venivano già
rimossi per intero.

## Totale su tutti gli strumenti e le sei lingue

| Lingua | Prima | Dopo | Δ | Δ% |
|---|---:|---:|---:|---:|
| Italiano | 649892 | 620574 | -29318 | -4.51% |
| Inglese | 649754 | 620430 | -29324 | -4.51% |
| Spagnolo | 650102 | 620782 | -29320 | -4.51% |
| Francese | 650296 | 620973 | -29323 | -4.51% |
| Tedesco | 649912 | 620590 | -29322 | -4.51% |
| Svedese | 649930 | 620610 | -29320 | -4.51% |

## Testi personalizzati

Nessun testo del DB viene toccato. La correzione è solo nel codice di
compattazione; i testi di fabbrica non cambiano, quindi non serve il meccanismo
#776.

## Parità

Chat, streaming, anteprima e Prompt Lab usano lo stesso `fit_context`. Il test
`backend/tests/test_compaction_theory_58.py` verifica sullo stesso input che i
quattro percorsi producano lo stesso envelope compatto, con teoria assente e
blocchi protetti presenti.
