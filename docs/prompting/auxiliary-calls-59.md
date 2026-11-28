# Chiamate ausiliarie: misura separata e selezione deterministica (#59)

Un turno di chat può chiamare il modello in quattro punti diversi: la **risposta
principale**, il **controllo automatico** del turno (`thread_guard`), il **router
delle skill** e la **riduzione generativa della sintesi** (`journey_context`).
Questo punto li misura separatamente, rende deterministiche le selezioni del
router già decise dal codice e rende configurabile l'ambito del controllo
automatico, **senza cambiare il default**. Nessuna chiamata LLM a pagamento:
il confronto usa un client modello finto.

## Metodo

- **Client finto**: `RecordingService` (in `backend/tests/test_auxiliary_calls_59.py`)
  estende `AIService` e sostituisce i tre punti in cui il codice chiama il
  provider — `get_response`, `stream_response`, `call_model` — registrando ogni
  chiamata e restituendo testo fisso (`"Risposta fissa di prova."`, un verdetto
  JSON sano, `["approved-strategies"]`). Nessuna rete, nessuna chiave, nessun
  costo.
- **Token**: `backend.model_context.estimate_tokens` (`ceil(byte UTF-8 / 3) + 8`),
  la stima conservativa già usata dal repo. Ingresso = system + messaggio (+
  cronologia quando presente), uscita = testo fisso. Non è un tokenizer del
  modello: i valori servono al confronto.
- **Perimetro**: gli stessi 101 turni d'ingresso (tutti gli step attivi dei 12
  strumenti) × 6 lingue già usati da #57 e #58, con i testi di fabbrica nel DB e
  senza cronologia. La **latenza non si misura qui**: richiede un provider reale
  e il permesso del proprietario.
- **Prima/dopo**: il default del controllo automatico e del router non cambia,
  quindi chiamate e token del caso di serie sono identici prima e dopo. Le due
  variazioni sono la selezione deterministica del router (sotto) e la politica
  configurabile, che resta una **proposta** e non altera il default.

## Chiamate per turno d'ingresso

| Punto | Chiamate/turno | Prima | Dopo | Note |
|---|---:|---:|---:|---|
| Risposta principale | 1 | 1 | 1 | anche in streaming: una chiamata logica |
| Controllo automatico | 1 (se attivo) | 1 | 1 | ambito predefinito: ogni step, come oggi |
| Router delle skill | 0 | 0 | 0 | configurazione di serie: nessun residuo |
| Riduzione della sintesi | 0 al turno d'ingresso | 0 | 0 | 1 chiamata per parte solo nei passi di sintesi con trascritto lungo |

## Token per lingua (101 turni d'ingresso)

Somma su tutti gli strumenti, senza cronologia. Prima e dopo coincidono.

| Lingua | Main input | Main output | Controllo input | Controllo output | Router |
|---|---:|---:|---:|---:|---:|
| Italiano | 651624 | 1616 | 127372 | 5151 | 0 |
| Inglese | 651482 | 1616 | 127372 | 5151 | 0 |
| Spagnolo | 651827 | 1616 | 127372 | 5151 | 0 |
| Francese | 652026 | 1616 | 127372 | 5151 | 0 |
| Tedesco | 651639 | 1616 | 127372 | 5151 | 0 |
| Svedese | 651660 | 1616 | 127372 | 5151 | 0 |

Il controllo automatico costa circa **1.261 token di ingresso e 51 di uscita**
per turno, su ogni step di ogni strumento. È il punto più ridondante quando
l'installazione non ha bisogno di un verdetto su ogni turno.

## Token per strumento e lingua (main + controllo)

<details><summary>Matrice completa: token di ingresso (sopra) e di uscita (sotto)</summary>

Ingresso:

| Strumento | Italiano | Inglese | Spagnolo | Francese | Tedesco | Svedese |
|---|---:|---:|---:|---:|---:|---:|
| QSA | 91569 | 91515 | 91641 | 91699 | 91589 | 91572 |
| QSAr | 79013 | 78970 | 79091 | 79106 | 79022 | 79066 |
| ZTPI | 58281 | 58291 | 58307 | 58305 | 58310 | 58296 |
| SAVICKAS | 61706 | 61697 | 61708 | 61719 | 61700 | 61693 |
| QPCS | 75091 | 75087 | 75104 | 75101 | 75069 | 75069 |
| QPCC | 78512 | 78505 | 78522 | 78521 | 78503 | 78510 |
| QAP | 62436 | 62433 | 62448 | 62452 | 62419 | 62423 |
| IDEA | 56527 | 56522 | 56527 | 56524 | 56514 | 56522 |
| EVENTO_STUDIO | 61897 | 61880 | 61904 | 61936 | 61915 | 61908 |
| EVENTO_PROFESSIONALE | 61935 | 61918 | 61941 | 61974 | 61953 | 61946 |
| OBIETTIVO_STUDIO | 45631 | 45632 | 45621 | 45643 | 45632 | 45634 |
| OBIETTIVO_DOCENZA | 46398 | 46404 | 46385 | 46418 | 46385 | 46393 |

Uscita:

| Strumento | Italiano | Inglese | Spagnolo | Francese | Tedesco | Svedese |
|---|---:|---:|---:|---:|---:|---:|
| QSA | 737 | 737 | 737 | 737 | 737 | 737 |
| QSAr | 670 | 670 | 670 | 670 | 670 | 670 |
| ZTPI | 536 | 536 | 536 | 536 | 536 | 536 |
| SAVICKAS | 536 | 536 | 536 | 536 | 536 | 536 |
| QPCS | 603 | 603 | 603 | 603 | 603 | 603 |
| QPCC | 603 | 603 | 603 | 603 | 603 | 603 |
| QAP | 536 | 536 | 536 | 536 | 536 | 536 |
| IDEA | 536 | 536 | 536 | 536 | 536 | 536 |
| EVENTO_STUDIO | 603 | 603 | 603 | 603 | 603 | 603 |
| EVENTO_PROFESSIONALE | 603 | 603 | 603 | 603 | 603 | 603 |
| OBIETTIVO_STUDIO | 402 | 402 | 402 | 402 | 402 | 402 |
| OBIETTIVO_DOCENZA | 402 | 402 | 402 | 402 | 402 | 402 |

</details>

## Router delle skill: selezione deterministica

La configurazione di serie **non chiama mai** il modello per il router: le
condizioni delle skill lasciano al massimo una skill primaria per intenzione e
al massimo due opzionali, entro la soglia. La regola deterministica rende
esplicito il caso già deciso e lo copre con un test:

- un **solo candidato** in un gruppo con soglia ≥ 1 è per forza quello giusto;
- un gruppo che **entra tutto nel limite** non richiede una scelta;
- una soglia **0** non ammette skill opzionali: nessuna skill e nessuna chiamata.

| Scenario | Prima | Dopo |
|---|---:|---:|
| Configurazione di serie, 101 turni × 6 lingue | 0 chiamate | 0 chiamate |
| Un solo candidato opzionale, soglia ≥ 1 | 0 chiamate | 0 chiamate |
| Soglia 0 con un opzionale | 1 chiamata (~161 token ingresso, 10 uscita), nessuna skill | 0 chiamate, nessuna skill |

Oltre il limite il modello può ancora cambiare l'esito, quindi la chiamata
resta; un guasto continua a degradare sul fallback deterministico.

## Riduzione della sintesi

Solo i **12 turni d'ingresso di sintesi per lingua** (uno per strumento) possono
attivare la riduzione, e solo quando il trascritto supera il tetto. Con un
trascritto sintetico di ~68.400 caratteri:

| Parte | Chiamate | Ingresso | Uscita | Copertura |
|---|---:|---:|---:|---|
| 9 parti da 8.000 caratteri | 9 | 24187 | 144 | `complete` |

La riduzione è una chiamata per parte: il costo cresce con la lunghezza del
trascritto, non con lo strumento. Non si tocca qui: ridurla richiederebbe
evidenze sulla fedeltà delle sintesi, che questo punto non produce.

## Politica configurabile del controllo automatico

La configurazione esiste già in `Config` ed è letta dall'API admin del guardiano:

| Chiave | Valore |
|---|---|
| `thread_guard_scope` | JSON `{"mode": "always" \| "selected" \| "never", "instruments": [...], "steps": [...]}` |

- **Assente o `always`**: ogni step di ogni strumento. È il **default**, identico
  al comportamento attuale.
- **`selected`**: solo gli strumenti e gli step elencati (match su strumento o
  step). Le liste vuote sono rifiutate per non spegnere il controllo per errore.
- **`never`**: il controllo non gira, senza toccare il preset.

`GET /admin/thread-guard` restituisce anche `scope`; `PUT` lo accetta come campo
facoltativo e, se assente, conserva la politica salvata. Il pannello admin non
invia `scope`, quindi salvare provider e modello dal pannello lascia la politica
com'è. `enabled`, provider e modello restano invariati: nessun cambio automatico
del modello operativo.

### Raccomandazioni (proposte, default invariato)

Misura su un'installazione con il guardiano attivo, 101 turni d'ingresso per
lingua:

| Politica proposta | Controllo: chiamate per lingua | Controllo: token ingresso |
|---|---:|---:|
| `always` (default attuale) | 101 | 127372 |
| `selected` sui soli 12 step di sintesi | 12 | 15133 |

Il risparmio è reale ma **non viene applicato d'ufficio**: il controllo su ogni
turno può servire dove il counselor può uscire dal mandato. Va scelto dal
proprietario dopo aver letto i verdetti nei log, non dedotto da questa misura.
Nessuna riduzione dei controlli senza evidenze; il default non cambia.

## Latenza (non misurata qui)

La latenza reale dipende dal provider e non si misura in questo punto. Comando
ripetibile, **solo con autorizzazione del proprietario** e un provider reale
configurato, per misurare in seguito ogni punto separatamente:

```sh
# Misura le stesse quattro categorie con un provider reale.
python -m pytest backend/tests/test_auxiliary_calls_59.py -q
# Sostituire RecordingService con AIService reale (provider e chiave configurati)
# e registrare tempo per categoria: main, check, router, reduction.
```

## Riproduzione e verifica

```sh
python -m pytest backend/tests/test_auxiliary_calls_59.py \
  backend/tests/test_skills_router.py backend/tests/test_thread_guard.py
```

I test verificano che: le quattro categorie siano contate separatamente; il
router non chiami il modello per un solo candidato; l'ambito `always`,
`selected` e `never` del controllo sia rispettato; la riduzione chiami una volta
per parte. I testi del DB non vengono toccati.
