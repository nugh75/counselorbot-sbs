# «Pensare il futuro» (FUTURO)

Percorso guidato a intervista per studente e docente, che **sostituisce il
vecchio Consiglio orientativo** (la rimozione è il compito 3/3, #1053). Tono
maieutico, nessun voto, nessuna etichetta, nessuna diagnosi; le scelte sono
reversibili. Fondamenti: GreenComp (JRC 2022), Life Design di Soresi e Nota,
competenze strategiche e prospettiva temporale di Margottini e La Rocca.

Codice strumento: `FUTURO`. Prompt, passi e testi di chiusura vivono nel
registry come gli altri percorsi a intervista (livello 2 per gli step).

## I sette passi

| # | id | Contenuto |
|---|---|---|
| 0 | `futuro-patto` | patto di collaborazione; età e scuola, se la persona vuole, per calibrare il linguaggio |
| 1 | `futuro-accende` | cosa mi accende: passioni extrascolastiche, apprendimento informale, motivazione intrinseca |
| 2 | `futuro-sguardo` | come guardo il futuro: emozioni e orizzonte temporale |
| 3 | `futuro-riconosco` | mi riconosco? card di punti di forza, confronto con i dati senza correggere |
| 4 | `futuro-mondo` | il mondo che vorrei: un problema, gli attori, possibili azioni (valori e complessità GreenComp) |
| 5 | `futuro-scenari` | tre futuri possibili, scelti e modificabili |
| 6 | `futuro-passo` | un primo passo in circa due settimane; proposta di salvataggio come obiettivo |

Il passo 0 è anche l'accordo: il frontend avanza quando la persona scrive
l'accettazione (come Evento e Savickas). I dati dei questionari presenti nel
contesto sono **contesto implicito**: non vengono riassunti, citati come
punteggi o trasformati in verdetti.

## Blocchi privati strutturati

I blocchi non raggiungono mai la persona: `backend/routes/chat.py` li estrae e
li restituisce al client, che li mostra solo dopo. Un blocco assente o
illeggibile non inventa nulla.

- **Card (passo 3)** — `backend/futuro_blocks.py`, recinto ` ```futuro_cards `.
  `{"cards":[{"text":"...","kind":"real|near|opposite|distractor","note":"..."}]}`.
  Da 4 a 8 card; `kind` fuori contratto vale `real`. Risposta: `futuro_cards`.
- **Scenari (passo 5)** — stesso modulo, recinto ` ```futuro_scenarios `.
  `{"scenarios":[{"title":"...","story":"...","steps":["..."]}]}`. Esattamente
  tre scenari (oltre il terzo vengono scartati); storia e passi sono calibrati
  sull'età. Risposta: `futuro_scenarios`.
- **Obiettivo (passo 6)** — riusa il contratto degli Obiettivi
  (`backend/goal_draft.py`, recinto ` ```goal `) e la risposta `goal_draft`.
  La chat **propone** «Salva come obiettivo»; non scrive nulla.

Gli errori di formato si scartano, non si indovinano. Le direttive dei blocchi
sono nel contratto di turno per `futuro-riconosco`, `futuro-scenari` e (tramite
`goal_draft`) per la sintesi `futuro-passo`.

## Salvataggio dell'obiettivo

Nessuna scrittura automatica. Il salvataggio avviene solo su azione esplicita
della persona, con l'API esistente `POST /user/goals` (obiettivi personali).
Il percorso non crea obiettivi, tappe o risultati da sé.

## Notice «Come pensa il futuro»

`backend/futuro_notice.py` legge **solo** la conversazione FUTURO dello
studente (`collect_sources(..., instrument="FUTURO")`) e produce una lettura
**descrittiva**, non valutativa, con citazioni verificate contro le fonti
correnti a ogni lettura. Sezioni: cosa lo motiva; atteggiamento verso il futuro;
autopercezione rispetto ai dati (come domande da esplorare); valori e temi
(aree GreenComp emerse o no); scenario scelto e primo passo; 3–4 spunti per il
colloquio.

Come il Noticing esistente, la GET non chiama il modello: ogni blocco si genera
a parte con una POST sul `chunk` corrente; un blocco cambiato non riusa la cache
e restituisce 409. Le tabelle `futuro_notices` (una riga per blocco) e
`futuro_notice_notes` sono create in modo idempotente all'avvio (`create_all` +
`ensure_tables` registrata in `backend/main.py`).

### Autorizzazioni

- **Studente**: vede e scrive note solo sul proprio notice (`/user/futuro-notice`).
- **Docente della classe**: vede il notice degli studenti della sua classe e
  scrive note (`/admin/groups/{group_id}/students/{username}/futuro-notice`).
  Classi visibili/proprie e appartenenza corrente, come il Noticing; un altro
  docente riceve 403.
- **Note append-only**: autore, ruolo (`student`/`teacher`) e testo restano come
  scritti; nessuna API modifica o cancella le note altrui.

### API

| Metodo | Percorso | Uso |
|---|---|---|
| GET | `/user/futuro-notice` | stato, sezioni, spunti e note del proprio notice |
| POST | `/user/futuro-notice?chunk=HASH` | genera un blocco |
| GET/POST | `/user/futuro-notice/notes` | legge / aggiunge una nota |
| GET | `/admin/groups/{group_id}/students/{username}/futuro-notice` | notice per il docente |
| POST | `.../futuro-notice?chunk=HASH` | genera un blocco |
| GET/POST | `.../futuro-notice/notes` | legge / aggiunge una nota |

## Interfaccia

- **Chat studente.** Al passo `futuro-riconosco` la risposta apre una griglia di
  card selezionabili (pulsanti con `aria-pressed`); il `kind` resta interno e
  non viene mai mostrato. «Invia la scelta» manda in chat un messaggio naturale
  con le card scelte. Al passo `futuro-scenari` compaiono tre card con titolo,
  racconto e passi: «Scelgo questo» invia la scelta, «Modifica» apre un campo
  precompilato che la persona corregge prima di inviare. Al passo
  `futuro-passo` la bozza dell'obiettivo usa lo stesso `GoalDraftCard` degli
  Obiettivi: il salvataggio avviene solo su «Salva come obiettivo».
- **Lettura condivisa.** `FuturoNoticePanel` mostra stato, sezioni, citazioni
  verificate, spunti per il colloquio e note; la generazione segue i chunk
  pendenti come il Noticing. Studente: nella pagina Compilazioni, sotto i
  risultati di una sessione FUTURO. Docente: scheda «Pensare il futuro» nella
  pagina classe, accanto a «Consiglio orientativo», con l'elenco studenti e lo
  stesso pannello. Le note mostrano autore, ruolo e data e sono append-only.
- **Testi.** Le stringhe dell'interfaccia vivono in
  `frontend/src/lib/i18n-futuro.ts` nelle sei lingue. Nessun testo parla di
  voti, etichette o diagnosi.

## Migrazioni idempotenti

- Passi: `chat_logic._ensure_questionnaire_guided_steps` semina i sette passi
  solo su percorso vuoto, con etichette nelle sei lingue.
- Counselor: `counselor_scope.extend_futuro_counselors` (marker
  `counselor_scope_futuro_v1`) fa servire FUTURO a chi serve SAVICKAS.
- Motore di skill: `skills_seed.apply_futuro_path_policy` (marker
  `skills_futuro_v1`) accoda FUTURO alla lista esistente.
- Tabelle notice/note: `futuro_notice.ensure_tables`.

## Verifica

Test isolati su Postgres (`backend/tests/test_futuro.py`): passi seminati e
idempotenti, prompt registrati e allineati, parsing dei tre blocchi, obiettivo
solo su richiesta, notice e note con studente, docente della classe e altro
docente. Nessuna chiamata LLM reale.
