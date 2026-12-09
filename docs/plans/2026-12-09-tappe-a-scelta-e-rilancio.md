# Tappe a scelta dello studente e fine delle domande di rilancio — progetto

> Documento di progetto (nessun codice applicativo). Ogni fetta del §7 è una PR
> indipendente; le issue si creano dopo le «Decisioni per l'utente» (§11).
> Studio fatto su `main` 122b2cbf; l'interruttore delle direttive è letto dal ramo
> `feat/experimental-directives` (PR #1146, in bozza).
> Esplorazione chiusa in anticipo: report/PDF, statistiche, voce e dettagli del
> simulatore (F6, F7, F1) sono **da verificare in fase di build**.

## 1. Obiettivo

Richiesta dell'utente: «Le domande di rilancio dovrebbero essere eliminate […] ogni
volta ne dà una nuova e diventa troppo dispersivo. […] lo studente dovrebbe decidere
nelle tappe quale tappa deve essere la successiva. E però deve ricordare le tappe che
mancano per poi riprenderle. Questo ovviamente nei percorsi a tappe dove non ci sono
passi che devono seguire una determinata linea.»

Due risultati, misurabili separatamente:

1. **Rilancio**: il counselor non chiude più ogni risposta con una domanda nuova. Una
   tappa ha la sua domanda d'apertura; dopo, le risposte chiudono con una restituzione.
   Su «solo la sintesi» e «pausa» la chiusura non contiene mai una domanda.
2. **Tappe a scelta**: nei percorsi senza linea obbligata lo studente sceglie la tappa
   successiva; il sistema ricorda tappe fatte e mancanti (anche dopo una pausa o una
   ripresa) e la sintesi finale sa che cosa è stato coperto.

Non-obiettivi: riscrivere i prompt di fabbrica prima della misura; cambiare i percorsi
lineari; toccare Idea (non ha sequenza); toccare i percorsi essenziali (QSA/Obiettivo
essenziale, lineari per costruzione); nuove tabelle.

Anti-obiettivi: un counselor muto che lascia lo studente senza appiglio; un menu di
tappe a ogni risposta; una sintesi che parla di tappe mai svolte.

## 2. Come funziona oggi (con prove)

### 2.1 Da dove nascono le domande di rilancio

| # | Fonte | Prova | Effetto |
|---|---|---|---|
| R1 | Contratto del turno, regola «spiega e controlla» | `backend/prompt_contract.py:47-56` (`EXPLAIN_AND_CHECK`: «Then close with a check as the turn's only question»), applicata a ogni passo di esplorazione in `turn_contract` (`:491-495`) | Ogni turno in cui entra un concetto **deve** chiudere con una domanda. È la fonte principale. |
| R2 | Prompt dei passi | `backend/prompts/qsa_step_sl_*.md` («Close by asking exactly ONE open question»), `evento_step_*.md` e `futuro_step_*.md` («Ask exactly ONE open question … In later turns ask …»), `backend/qpcc.py:68` («exactly ONE open question **per turn**»), `backend/qsa_essential.py:79` («end with ONE question»); test che lo impone: `backend/tests/test_single_question_prompts.py:64-95` | La domanda è prescritta **a ogni turno**, non una volta per tappa. |
| R3 | Contratto di auto-domanda / facilitazione | `backend/prompt_contract.py:149-290` (`_self_questioning_contract`, `_facilitation_contract`) | Invito ricorrente a formulare una domanda per sé. |
| R4 | Scelta guidata e promemoria di direzione | `backend/prompts/guided_choice_directive.md` («offer ONE choice … stay with this topic or continue the path»); `backend/step_closure.py:24-40` (ogni 5 scambi «offer ONE choice») | Altra domanda, di navigazione. |
| R5 | Consigli | `backend/prompt_contract.py:509-519` («the one question is about that action») | Domanda anche nei turni di consiglio. |
| R6 | Trattenuta (sintesi/pausa) solo sul marcatore | `backend/routes/chat.py:874-875` e `:1404` (`if hold_step or truncated: control_signals = []`): il codice toglie `AVANZA_STEP`, il testo resta com'è | Terzo giro: «Le risposte contengono ancora domande di rilancio» (`docs/audit/terzo-giro-pilota.md:17,35-37`, worktree conversation-sim). |
| R7 | Compattazione | versioni compatte delle stesse regole (`prompt_contract.py:53-55`, `guided_choice_directive_compact.md`) | La forma breve conserva «end with ONE check». |

R1 e R6 si contraddicono nello stesso envelope: `guided_choice_directive.md` dice «then
stop without a closing question», il contratto del turno dice «close with a check».
I modelli locali seguono R1.

### 2.2 Come si passa di tappa

- Backend: l'ordine è `guided_steps.sort_order` (`backend/models.py:219-229`). Il
  contesto di percorso dice al modello «Next guided step: X» e di emettere
  `[[AVANZA_STEP]]` (`backend/chat_logic.py:1182-1200`). Il marcatore esce dal testo e
  arriva al client come `control_signals` (`backend/control_markers.py`).
- Web: `advancePhase` va sempre a `phases[indice+1]`
  (`frontend/src/components/qsa/GuidedChatInterface.tsx:1489-1503`). **Esiste già** un
  pannello «Percorso» in cui ogni tappa è cliccabile dopo l'accordo iniziale
  (`:1873-1886`, `selectPhase` `:1435-1444`, `canSelectPhase` in
  `frontend/src/lib/guided-navigation.ts:31-33`), con `visited`/`completed`
  (`guided-navigation.ts:19-26`) salvati nello snapshot congelato
  (`backend/schemas.py:1254`, `frontend/src/lib/auto-freeze.ts`).
- Telegram: un solo pulsante «Avanti» → indice+1
  (`backend/telegram_state.py:662-666, 751-763`); stato = `step_id` corrente
  (`backend/models.py:1441-1459`).
- Sintesi: legge tutta la sessione dai log (`backend/journey_context.py:30-46`), quindi
  non dipende dall'ordine; non sa però quali tappe sono state saltate.
- Memoria di sessione: `completed_steps` salva **etichette**, non id
  (`backend/memory_service.py:355-365`).
- Completamento per i percorsi di classe: marcatore sull'ultimo passo o sulla
  conclusione (`backend/class_path_completion.py:35-52`): l'ordine interno non conta.
- Simulatore: scorre i passi in ordine (`scripts/simulate_conversations.py:508-660`,
  ramo `chore/conversation-simulation`), modi `fixed|signal|choice|scripted`.

Quindi la libertà di scelta sul web c'è già a metà (pannello laterale); mancano: la
distinzione libero/lineare, un counselor che non spinge alla «prossima» tappa, un
avanzamento che propone le tappe rimaste, la memoria lato server, Telegram, la sintesi
consapevole e il simulatore.

## 3. Classificazione dei percorsi

Prova = elenco dei passi in `backend/prompt_config.py` (riga della lista) e testo dei
prompt. «Blocco libero» = tappe che leggono ciascuna un gruppo di fattori/aree diverso,
senza usare ciò che è emerso nelle altre.

| Strumento | Tipo | Apertura fissa | Blocco libero | Chiusura fissa | Prova |
|---|---|---|---|---|---|
| QSA | **Tappe libere** | `intro`, `cognitive`, `affective` (lettura del profilo) | `sl-elaboration`, `sl-selfcontrol`, `sl-motivation`, `sl-emotions`, `sl-attribution`, `sl-social` | `sl-synthesis`, `sl-strategies` | `prompt_config.py:1753-1844`; ogni `qsa_step_sl_*.md` legge solo i propri fattori («Second-level reading of …: C1, C5, C7») |
| QSAr | **Tappe libere** | `qsar-intro`, `qsar-cognitive`, `qsar-affective` | `qsar-processing`, `qsar-selfcontrol`, `qsar-motivation`, `qsar-emotions`, `qsar-attributions` | `qsar-synthesis`, `qsar-strategies` | `prompt_config.py:1846-1975` |
| ZTPI | **Tappe libere** | `ztpi-intro` | `ztpi-t1` … `ztpi-t5` | `ztpi-btp`, `ztpi-strategies` | `prompt_config.py:1977-2086` |
| QPCC | **Tappe libere** | `qpcc-intro` (patto), `qpcc-profilo` | `qpcc-comunicazione`, `qpcc-controllo`, `qpcc-volizione`, `qpcc-elaborazione`, `qpcc-convinzioni` | `qpcc-sintesi`, `qpcc-strategie` | `prompt_config.py:2676-2826` |
| QAP | **Tappe libere** | `qap-intro` (patto), `qap-profilo` | `qap-preoccupazione`, `qap-controllo`, `qap-curiosita`, `qap-fiducia` | `qap-sintesi`, `qap-strategie` | `prompt_config.py:2828-2959` |
| QPCS | **Tappe libere** | `qpcs-intro`, `qpcs-profilo` | `qpcs-emozioni`, `qpcs-comunicazione`, `qpcs-volizione`, `qpcs-apprendimento`, `qpcs-fiducia` | `qpcs-sintesi`, `qpcs-strategie` | `prompt_config.py:2505-2674` |
| Savickas | **Lineare** (protocollo; vedi D6) | patto | — | `savickas-final` | `prompt_config.py:2088-2253`; l'intervista di costruzione di carriera ha ordine canonico, i ricordi precoci per ultimi |
| Evento significativo (studio/professionale) | **Lineare** | — | — | — | `prompt_config.py:2255-2274`; «step N of 6», fatto → cosa ha funzionato → cosa no → rilettura → prossima volta: ogni tappa usa la precedente |
| Pensare al futuro | **Lineare** | — | — | — | `prompt_config.py:2300-2315`; `futuro_step_scenari.md`: «From what the person said so far…» |
| Obiettivo (studio/docenza) | **Lineare** | — | — | — | `prompt_config.py:2366-2385`; la bozza si costruisce passo dopo passo, avanza sul segnale (`frontend/src/lib/interview-path.ts:25`) |
| RIASEC | **Lineare** | — | — | — | `prompt_config.py:2961-3078`; forti → deboli → percorsi da esplorare |
| Idea | Fuori ambito | — | — | — | nessuna sequenza (`prompt_contract.py:557`) |
| Percorsi essenziali | **Lineare** | — | — | — | `backend/qsa_essential.py` (fasi virtuali) |

Dubbi lasciati all'utente: le due letture del profilo QSA/QSAr (cognitivi, affettivi)
restano apertura fissa o entrano nel blocco libero (D5); Savickas lineare o libero (D6).

## 4. Rilancio: opzioni e raccomandazione

Regola proposta (comune alle opzioni): **una domanda per tappa, all'apertura**. Nei
turni successivi il counselor risponde, restituisce ciò che è emerso e chiude con
un'affermazione. Un'altra domanda è ammessa solo se la risposta dello studente non è
utilizzabile senza un chiarimento. Su sola sintesi e pausa: nessuna domanda, mai.
Restano le domande necessarie: accordo iniziale («accetti?»), scelta su un'azione
proposta nei passi di consiglio.

| Opzione | Cosa fa | Pro | Contro |
|---|---|---|---|
| **A. Direttiva in coda** | Una chiave `no_follow_up` in `experimental_directives.DIRECTIVES`: testo in inglese aggiunto in fondo al prompt | Minima (≈10 righe), zero rischio da spenta, è il metodo approvato così com'è | Resta nell'envelope la regola opposta (R1, R2): prompt contraddittorio, i modelli piccoli seguono quella che capita; più token |
| **B. Contratto consapevole del turno** *(raccomandata)* | Con la chiave accesa `turn_contract` usa una variante senza «close with a check» e aggiunge un blocco `[QUESTION BUDGET]` deciso dal codice: apertura della tappa → «poni la domanda della tappa»; turni successivi → «la domanda della tappa è già stata posta: chiudi con un'affermazione». Il conteggio dei turni esiste già (`step_closure.count_step_assistant_exchanges`). Il blocco è l'ultima istruzione, quindi prevale anche sui prompt di passo personalizzati nel DB senza toccarli | Nessuna contraddizione; istruzione diversa per turno (il modello non deve contare); meno token; sempre dietro interruttore | Tocca `prompt_contract.py`/`chat_preparation.py` (rami condizionati dalla chiave); più test |
| **C. Filtro dopo la generazione** | Il codice toglie la frase interrogativa finale | Garanzia deterministica | Può amputare domande legittime (accordo, chiarimento); in streaming il testo compare e poi sparisce; regole per sei lingue |

**Raccomandazione: B per il dialogo normale + C limitata ai soli turni di trattenuta**
(sintesi/pausa già riconosciuti da `control_markers.guided_hold_intent`), dove la regola
è assoluta e il rischio di amputare è nullo. Due chiavi, due PR, due misure:
`no_follow_up` (B) e `hold_no_question` (C ristretta).

Che cosa sostituisce il «motore» della domanda: le risposte rapide già presenti nei
percorsi a intervista (`interview-path.ts:100-117`: riformula, rifletti, pronto per il
prossimo tema), le domande suggerite per passo (`GuidedStepQuestion`,
`backend/models.py:232-245`) e, nei percorsi liberi, il selettore delle tappe (§5).
Per questo la fetta F2 estende le risposte rapide ai percorsi a punteggio.

Promozione a produzione (solo dopo esito positivo, fetta F8): riscrittura dei testi di
fabbrica (`ONE open question per turn` → una per tappa), aggiornamento di
`test_single_question_prompts.py` e del registro (`prompt_registry.py`), estensione
**in append** dei prompt di passo personalizzati nel DB, rimozione della chiave.

## 5. Tappe a scelta: architettura

### 5.1 Chi sa quali tappe sono libere

Un modulo puro `backend/stage_layout.py` con gli id del blocco libero per strumento
(tabella §3) e tre funzioni:

- `free_stage_ids(questionnaire_type) -> frozenset[str]`
- `stage_kind(step) -> "opening" | "free" | "closing" | "linear"`
- `stage_progress(db, session_id, questionnaire_type, username) -> StageProgress`
  con `covered: list[str]`, `missing: list[str]`, `current: str | None`.

`/qsa/guided-ui-texts` (`backend/routes/chat.py:443`) aggiunge a ogni passo il campo
`free_order: bool`. Un passo personalizzato aggiunto da un amministratore non è
nell'elenco, quindi resta fisso (comportamento prudente).

Scartato per ora: colonna `guided_steps.free_order` modificabile dall'admin (serve una
migrazione, reversibile ma non necessaria finché gli id sono quelli di fabbrica) — D7.

### 5.2 Memoria delle tappe fatte e mancanti (nessuna migrazione)

- **Fonte lato server**: i log della chat, che hanno già `session_id`, `phase`,
  `username` (`backend/models.py:179-203`). Una tappa è **coperta** quando nella
  sessione c'è almeno un messaggio dello studente in quella fase (esclusi gli
  approfondimenti, come in `step_closure.count_step_assistant_exchanges`). È la stessa
  evidenza che legge la sintesi: «coperta» e «usabile nella sintesi» coincidono.
- **Web**: `GuidedNavigation.visited/completed` resta com'è e continua a viaggiare nello
  snapshot congelato; al caricamento senza snapshot il client chiede
  `GET /api/guided/progress?session_id=&questionnaire_type=` e ricostruisce le spunte.
- **Ripresa**: dopo una pausa o da un altro dispositivo si riprende la stessa sessione
  («Riprendi», già esistente): il pannello mostra fatte/mancanti e apre sul selettore,
  non sulla tappa successiva in ordine. Sessione nuova = percorso nuovo (D4).
- **Telegram**: `session_id` è già nello stato; il progresso si calcola con la stessa
  funzione. Nessuna colonna nuova.

### 5.3 Interfaccia (struttura, da validare prima del codice)

Fine di una tappa libera (web):

```
┌─ counselor ───────────────────────────────────────────────┐
│ …restituzione di ciò che è emerso, senza domanda finale.  │
└───────────────────────────────────────────────────────────┘
  Quale tappa vuoi fare adesso?            fatte 2 di 6
  [ Motivazione ] [ Gestione emotiva ] [ Stile attributivo ]
  [ Dimensione sociale ]
  [ Vai alla sintesi ]      [ Resto ancora su questa tappa ]
```

Pannello «Percorso»:

```
Percorso                                   5/11
 ✓ 0. Presentazione
 ✓ 1. Fattori cognitivi
 ✓ 2. Fattori affettivi
 ── Scegli tu l'ordine ──────────────
 ✓ Elaborazione e organizzazione
 ● Autocontrollo                 (in corso)
 ○ Motivazione                   da fare
 ○ Gestione emotiva              da fare
 ○ Stile attributivo             da fare
 ○ Dimensione sociale            da fare
 ── Alla fine ───────────────────────
 ○ Sintesi integrata        mancano 4 tappe
 ○ Strategie e consigli
```

Regole:

- Il selettore compare quando arriva `AVANZA_STEP` su una tappa libera, o quando lo
  studente preme «Prossima tappa». Nelle tappe fisse e nei percorsi lineari tutto resta
  com'è (`phases[indice+1]`).
- Nel blocco libero i numeri d'ordine spariscono dalle etichette (non c'è un ordine).
- «Vai alla sintesi» con tappe mancanti chiede conferma una volta: «Mancano N tappe:
  … Fare la sintesi adesso o riprenderle?» (D3).
- Dopo la sintesi le tappe mancanti restano apribili; rientrando nella sintesi la si può
  rigenerare (`repeatCurrentStep` esiste già).
- Senza tappe mancanti il selettore non compare: si va alla sintesi.
- Testi nelle 6 lingue dell'interfaccia.

Telegram: dopo una tappa libera la tastiera mostra un pulsante per ogni tappa mancante
(`step:go:<id>`), più «Sintesi» e «Termina»; nelle altre resta «Avanti».

### 5.4 Counselor

Chiave `stage_choice` (prompt, quindi interruttore + chat gemelle). Con la chiave accesa
e la tappa corrente nel blocco libero, `_guided_path_context` sostituisce «Next guided
step: X» con un blocco:

```
[STAGES] Free-order block. Covered: <labels>. Still open: <labels>. After them: <synthesis label>.
The student chooses the next stage in the interface.
```

e l'istruzione: quando la tappa ha dato abbastanza, restituisci in 1-2 frasi ciò che è
emerso, di' in una frase che può scegliere tra le tappe rimaste (nominandole, senza
analizzarne i punteggi) e metti `[[AVANZA_STEP]]` sull'ultima riga; non proporre tu una
tappa e non aprirne una.

### 5.5 Compatibilità

| Area | Effetto |
|---|---|
| `AVANZA_STEP` | Invariato come marcatore: significa «tappa chiusa». È il client (web/Telegram) a decidere se andare avanti o mostrare la scelta. Nessun marcatore nuovo. |
| Ripresa chat / snapshot | Schema di `guided_navigation` invariato; gli snapshot vecchi restano validi. |
| Sintesi finale | Chiave `stage_coverage`: all'apertura della sintesi il codice aggiunge `[STAGE COVERAGE] Covered: … Not covered: …` e la regola: sintetizza solo le tappe coperte, nomina quelle non coperte in una frase come ancora aperte, senza leggerne i punteggi. |
| Report / PDF | Riga «Tappe svolte / non svolte» nel report di sessione; il trascritto resta cronologico. |
| Statistiche e percorsi di classe | `guided_chat_completed` resta legato all'ultimo passo/conclusione. In più l'evento di log porta `covered`/`missing` nei dettagli, per sapere quante sessioni chiudono con tappe non svolte. |
| Simulatore | Nuovo modo `--stage-order chosen` (ordine deciso dalla persona simulata, seme fisso) e scenario «copre k tappe, pausa, riprende, sintesi»; nuove misure al §8. |
| Voce | Nel modo vocale la scelta si fa toccando; scelta a voce = D8 (fetta opzionale F9). |
| Migrazioni | Nessuna nel disegno raccomandato. Se l'utente sceglie la colonna (D7): una colonna nullable, `downgrade` che la toglie. |

## 6. Vincoli globali

- Ogni modifica di prompt ha la sua chiave in `backend/experimental_directives.py`;
  config `experimental_directives` vuota = nessun effetto. Una chiave per PR.
- Si misura nell'istanza di test con chat gemelle prima della produzione.
- Testi dei prompt in inglese. Prompt di passo personalizzati nel DB: solo append.
- Migrazioni solo reversibili. Nessuna lettura del DB di produzione per lo sviluppo.
- Test su Postgres dedicato (`counselorbot_test`); mai `git add -A`.
- A ogni modifica di prodotto: guida funzionalità (`docs-counselorbot/`) e
  `guidance-refresh`.
- Valori buono/cattivo nei pannelli di misura: semaforo comune (`value-scale.ts`).

## 7. Piano a fette verticali

Ogni fetta: una PR, test prima del codice, spenta per default.

### F0 — Interruttore in main *(prerequisito, già scritto)*
Portare a termine la PR #1146 (`backend/experimental_directives.py`, 40 righe).
Accettazione: `pytest backend/tests/test_experimental_directives.py` verde; con config
vuota il prompt assemblato è byte-identico a prima.

### F1 — Misura del rilancio nel simulatore *(nessun cambio di prodotto)*
File: `scripts/simulate_conversations.py` (ramo simulatore), test nello stesso file
(`--self-test`).
- `ends_with_question(text, language) -> bool`: l'ultima frase visibile termina con `?`.
- In `turn_checks`: `closing_question` per ogni turno, `hold_closing_question` per i
  turni di sola sintesi/pausa; in `aggregate`: quota per modello/strumento.
Accettazione: sul terzo giro già registrato la quota esce senza rilanciare chat; la
base attuale è scritta nel diario degli esperimenti. Dipendenze: nessuna.

### F2 — `no_follow_up`: una domanda per tappa (opzione B)
File: `backend/experimental_directives.py`, `backend/prompt_contract.py`
(`EXPLAIN_NO_CHECK`, `question_budget(entry: bool, compact: bool) -> str`,
parametro `no_follow_up: bool = False` di `turn_contract`),
`backend/chat_preparation.py` (passa la chiave e `is_step_entry`),
`frontend/src/lib/interview-path.ts` (risposte rapide anche per QSA/QSAr/ZTPI/QPCS
quando la chiave è accesa: il flag arriva da `/qsa/guided-ui-texts`).
Test (`backend/tests/test_no_follow_up.py`):
- `test_off_is_byte_identical`: chiave spenta → envelope uguale alla base per tutti gli
  strumenti di `ALL_STEP_LISTS`.
- `test_entry_turn_keeps_stage_question`: apertura di `sl-motivation` → contiene la
  richiesta della domanda di tappa, non contiene «close with a check».
- `test_later_turn_forbids_closing_question`: secondo turno → `[QUESTION BUDGET]` è
  l'ultimo blocco di istruzioni e vieta la domanda finale.
- `test_agreement_and_advice_steps_unchanged`: `savickas-patto`, `qpcc-intro`,
  `sl-strategies` conservano la loro domanda.
- `test_custom_db_step_prompt_not_rewritten`: il prompt personalizzato resta intatto.
- `test_compact_variant_has_budget`: anche la forma compatta.
Accettazione: misura §8 con soglie rispettate. Dipendenze: F0, F1.

### F3 — `hold_no_question`: sintesi e pausa senza domanda (opzione C ristretta)
File: `backend/chat_logic.py` (`strip_closing_question(text: str) -> str`: toglie solo
l'ultima frase se interrogativa, mai l'unica frase), `backend/routes/chat.py` (le due
rotte, accanto a `if hold_step … control_signals = []`).
Test (`backend/tests/test_hold_no_question.py`): chiave spenta → testo invariato;
sintesi che chiude con domanda → domanda tolta, sintesi intatta; risposta di una sola
frase interrogativa → resta; `¿…?` e punto interrogativo dentro una citazione a metà
testo non vengono toccati; lo streaming manda nel frame finale il testo già pulito.
Accettazione: `hold_closing_question` = 0 nel giro di misura. Dipendenze: F0, F1.

### F4 — Tappe libere: classificazione, progresso, selettore web
File: `backend/stage_layout.py` (nuovo, §5.1), `backend/routes/chat.py`
(`free_order` nei passi; `GET /guided/progress`, solo per il proprietario della
sessione), `frontend/src/lib/guided-navigation.ts`
(`nextTargets(phases, freeIds, covered, current) -> { mode: 'next' | 'choose' | 'synthesis', options: string[] }`),
`GuidedChatInterface.tsx` (selettore, gruppi nel pannello, conferma prima della
sintesi), testi i18n. Dietro un flag di configurazione `stage_choice_ui` (spento =
interfaccia di oggi).
Test: `backend/tests/test_stage_layout.py` (ogni id di §3 esiste nei passi di fabbrica;
strumenti lineari → insieme vuoto; `stage_progress` conta solo i messaggi dello
studente, ignora gli approfondimenti e le sessioni altrui; endpoint 403 su sessione di
un altro utente); `guided-navigation.test.ts` (tappa fissa → `next`; tappa libera con
mancanti → `choose` con le sole mancanti; nessuna mancante → `synthesis`; percorso
lineare → sempre `next`; accordo non accettato → nessuna opzione).
Accettazione: su QSA si possono fare le 6 aree in ordine qualsiasi; ricaricando la
pagina o riprendendo da snapshot le spunte coincidono; Savickas/Evento/Futuro/Obiettivo
non cambiano (test di regressione esistenti verdi). Dipendenze: nessuna (F2 consigliata
prima, per non avere domanda + selettore insieme).

### F5 — `stage_choice`: il counselor propone le tappe rimaste
File: `backend/experimental_directives.py`, `backend/chat_logic.py`
(`_guided_path_context(..., progress: StageProgress | None)`).
Test (`backend/tests/test_stage_choice_context.py`): chiave spenta → contesto identico;
tappa libera → niente «Next guided step», blocco `[STAGES]` con coperte e mancanti nella
lingua della risposta e senza id; tappa fissa o percorso lineare → contesto di oggi;
ultima tappa libera rimasta → nomina la sintesi.
Accettazione: nelle chat gemelle il counselor non annuncia una tappa precisa e non
analizza i punteggi delle tappe non aperte. Dipendenze: F0, F4.

### F6 — `stage_coverage`: sintesi consapevole + report
File: `backend/chat_preparation.py` (blocco `[STAGE COVERAGE]` solo se `is_synthesis` e
percorso libero), `backend/routes/chat.py` (dettagli del log: `covered`, `missing`),
`frontend/src/components/qsa/SessionReport.tsx` e `backend/pdf_generator.py` (riga
tappe svolte/non svolte).
Test: chiave spenta → sintesi identica; con 2 tappe su 6 il blocco elenca le 4 mancanti;
tutte coperte → nessun elenco di mancanti; PDF con e senza tappe mancanti.
Accettazione: nel simulatore, sintesi dopo copertura parziale senza contenuti attribuiti
alle tappe non svolte (controllo §8). Dipendenze: F0, F4.

### F7 — Telegram
File: `backend/telegram_state.py` (`_step_keyboard(language, options)`, callback
`step:go:<id>`, `_advance_step` usa `stage_layout`).
Test (`backend/tests/test_telegram_stage_choice.py`): tappa libera → un pulsante per
tappa mancante + sintesi; `step:go:` con id non del blocco o già di un altro strumento →
rifiutato; percorso lineare → tastiera di oggi; ripresa (`flow:resume`) → tastiera con
le mancanti. Dipendenze: F4.

### F8 — Promozione dei prompt *(solo dopo verdetto positivo su F2/F3/F5/F6)*
Riscrittura dei testi di fabbrica, aggiornamento di `test_single_question_prompts.py`,
`prompt_registry.py`, migrazione **in append** dei prompt personalizzati, rimozione
delle chiavi promosse, guida funzionalità. Una PR per chiave promossa.

### F9 — Scelta della tappa a voce o per iscritto *(opzionale, D8)*
Marcatore `[[VAI_A_TAPPA:<id>]]` in `CONTROL_MARKERS` (backend + `control-markers.ts`,
il test di parità esiste), accettato solo per id del blocco libero ancora aperti.

### Ordine e dipendenze

```
F0 ──┬─ F2 ─┐
F1 ──┤      ├─ F8
     └─ F3 ─┤
F4 ──┬─ F5 ─┤
     ├─ F6 ─┘
     └─ F7        F9 (opzionale, dopo F5)
```

F1 e F4 partono subito e in parallelo (file diversi). F2 e F3 toccano entrambi il
turno di chat ma file diversi (`prompt_contract.py` vs `chat_logic.py`/`routes`).
F5 e F6 toccano `chat_logic.py`/`chat_preparation.py`: in sequenza.

## 8. Misura nell'istanza di test

Metodo: chat gemelle (stessa persona simulata, stesso profilo, stesso seme, stesso
modello), unica differenza la chiave accesa; solo modelli locali; una chiave per giro.

| Chiave | Misura diretta | Soglia proposta | Guardie (non devono peggiorare) |
|---|---|---|---|
| `no_follow_up` | quota di turni non d'apertura che chiudono con una domanda | da base (attesa ≈ 90-100%) a ≤ 20% | tappe completate per chat; lunghezza media della risposta dello studente; «disagio ignorato»; punteggio griglia v3; turni in cui lo studente dice di non sapere che cosa fare |
| `hold_no_question` | quota di turni di sola sintesi/pausa che chiudono con una domanda | 0% | sintesi non troncata (lunghezza ≥ 90% della gemella) |
| `stage_choice` | quota di chiusure di tappa libera in cui il counselor annuncia una tappa precisa o ne legge i punteggi | ≤ 5% | `AVANZA_STEP` ancora emesso a fine tappa; nessun id interno nel testo |
| `stage_coverage` | quota di sintesi dopo copertura parziale che attribuiscono contenuti a tappe non svolte | 0% | sintesi complete quando tutte le tappe sono coperte |

Verdetto per chiave (procedi / correggi / abbandona) nel diario degli esperimenti;
verifica umana a campione sulle chat con disagio.

## 9. Rischi

| Rischio | Mitigazione |
|---|---|
| Senza domanda lo studente si blocca | Domanda d'apertura per tappa, risposte rapide (F2), domande suggerite, selettore; guardia «non so che cosa fare» nella misura |
| I modelli locali ignorano il divieto | Il blocco è l'ultima istruzione ed è diverso per turno; se non basta, estendere C a tutti i turni non d'apertura (decisione su dati) |
| Il filtro toglie una domanda legittima | Attivo solo nei turni di trattenuta; mai sull'unica frase |
| Sintesi con poche tappe e poco materiale | Conferma prima della sintesi; `[STAGE COVERAGE]`; soglia minima = D3 |
| Prompt di passo personalizzati con «In later turns ask…» | Non si toccano; il blocco di bilancio viene dopo; in F8 solo append |
| Snapshot vecchi | Schema invariato; il progresso lato server ricostruisce le spunte |
| PR #1146 ferma | F1 e F4 non ne dipendono; F2/F3/F5/F6 sì |
| Simulatore su un ramo non in main | F1 lavora su quel ramo; non chiudere il workspace Orca che lo ospita |
| Etichette con numero («3.1 …») nel blocco libero | Solo resa in interfaccia; i dati non cambiano |

## 10. Che cosa resta al costruttore

Testo inglese esatto delle direttive (da proporre nella PR e mostrare prima di
applicare), microcopy nelle 6 lingue, forma visiva del selettore (dentro lo schema
§5.3), regole di divisione in frasi per `strip_closing_question`.

## 11. Decisioni per l'utente

> **Decise il 2026-12-09:** l'utente ha approvato tutte le opzioni raccomandate ★
> (1a 2a 3a 4a 5a 6a 7a 8a 9a 10a). F0 è fatto (#1146 mergiata). F9 resta fuori
> (D8a). Partenza su QSA e QSAr (D9a). Ogni fetta ha la sua issue nella milestone
> «Tappe a scelta e niente rilancio».

Rispondi con numero e lettera (es. «1a 2a 3b»). ★ = raccomandata.

**D1. Quante domande può fare il counselor in una tappa?**
- a) ★ Una all'apertura della tappa; dopo solo un chiarimento se indispensabile.
- b) Al massimo una ogni tre risposte.
- c) Nessuna, nemmeno all'apertura: solo se lo studente la chiede.

**D2. Come si ottiene?**
- a) ★ Contratto del turno deciso dal codice (opzione B) + filtro solo su sintesi/pausa.
- b) Solo una direttiva aggiunta in coda (opzione A), più rapida ma contraddittoria.
- c) Filtro su tutte le risposte (opzione C estesa).

**D3. Sintesi con tappe non ancora svolte?**
- a) ★ Permessa, con una conferma che elenca le tappe mancanti; restano apribili dopo.
- b) Permessa solo dopo almeno metà delle tappe libere.
- c) Bloccata finché tutte le tappe non sono svolte.

**D4. Che cosa significa «riprendere le tappe mancanti»?**
- a) ★ Riprendere la stessa sessione (anche giorni dopo o da un altro dispositivo): si
  riapre sul selettore con le tappe mancanti.
- b) Anche una sessione nuova sullo stesso strumento eredita le tappe già svolte.

**D5. Le letture del profilo QSA/QSAr (fattori cognitivi, fattori affettivi)?**
- a) ★ Restano apertura fissa: servono a leggere le aree dopo.
- b) Entrano nel blocco a scelta.

**D6. Savickas?**
- a) ★ Lineare: è un protocollo con ordine canonico.
- b) Le cinque domande a scelta, patto e sintesi fissi.

**D7. Dove vive l'elenco delle tappe libere?**
- a) ★ Nel codice (`stage_layout.py`): nessuna migrazione; i passi aggiunti a mano
  restano fissi.
- b) Colonna `free_order` su `guided_steps`, modificabile dal pannello admin
  (migrazione reversibile).

**D8. Scelta della tappa scrivendo o a voce («passiamo alla motivazione»)?**
- a) ★ Non ora: si sceglie con i pulsanti (web e Telegram); F9 resta opzionale.
- b) Subito, con il marcatore `[[VAI_A_TAPPA:id]]`.

**D9. Da quali strumenti si parte?**
- a) ★ QSA e QSAr (i più usati e i più misurati nel simulatore), poi gli altri quattro.
- b) Tutti e sei gli strumenti a tappe libere insieme.

**D10. Chi decide «tappa finita» nei percorsi liberi?**
- a) ★ Tutti e due: il counselor la segnala (`AVANZA_STEP`) e compare la scelta; lo
  studente può aprire la scelta in ogni momento.
- b) Solo lo studente: il counselor non segnala mai la fine.
