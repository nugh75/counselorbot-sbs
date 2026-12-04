# Contratto pedagogico unico — design

Data: 2026-12-04 · Stato: APPROVATO dall'utente il 2026-12-04

## Perché
La logica didattica dei percorsi guidati è: **durante i passi** la chat spiega i concetti e aiuta lo studente a esplorare; **nel passo dedicato** («Strategie e consigli» e simili), partendo da ciò che è emerso, dà consigli e aiuta ad affrontare decisioni.
Il codice oggi dice il contrario sulle spiegazioni (`EXPLANATIONS_POLICY` / `NO_UNSOLICITED` in `backend/prompt_contract.py:43-51`: spiegare solo se richiesto) e ripete le stesse regole in più punti. Il risultato: circa 2.900 token di contratti per turno, sovrapposti. Sul canale locale la sintesi QSA (`sl-synthesis`) arriva a 9.947/10.000 token e lo storico della chat viene scartato tutto (0 turni su 20).

## Obiettivi
- **Un solo contratto pedagogico** con ogni regola scritta una volta, per tipo di passo:
  - **intro**: accordo di lavoro;
  - **esplorazione**: spiega, controlla la comprensione, fa riflettere;
  - **consigli e decisioni**: proposte e scelte basate su ciò che è emerso.
- **Turno di esplorazione:**
  - quando entra in gioco un concetto (fattore, area, scala, significato di un punteggio), lo spiega in 2-4 frasi semplici, legate all'evidenza dello studente;
  - poi chiude con un **controllo**: ci sono domande di chiarimento? commenti su quanto detto? qualcosa da rispiegare o approfondire?;
  - il controllo è l'unica domanda del turno, e la domanda di riflessione arriva al turno successivo;
  - se lo studente chiede, si rispiega o si approfondisce;
  - niente nuove azioni pratiche: se lo studente le chiede, si dice che arrivano nel passo dedicato.
- **Passo consigli e decisioni:**
  - strategie certificate o approvate, collegate a ciò che è emerso;
  - aiuto a scegliere;
  - distinzione fra proposte del counselor e impegni dello studente.
- **Due forme per ogni regola:**
  - **piena** per il canale grande (API);
  - **compatta** per il canale locale (`ristretto`, #1129).
- Obiettivo sul canale locale: contratti totali ≤ 1.000 token (oggi circa 2.900), e la sintesi QSA conserva almeno 4 turni di storico.
- **Codice sparso ripulito**: le regole oggi duplicate escono dai punti dove si ripetono e restano solo nel contratto. Punti noti:
  - `qsa_essential.py:187`;
  - il blocco `[SYNTHESIS ADVICE]`;
  - le ripetizioni di «niente azioni pratiche» nei testi costruiti in `prompt_config.py`;
  - `chat_preparation.py:740`;
  - `[VISIBLE RESPONSE FORMAT]` e `[THINKING]`, dove si sovrappongono.
- Tutti i testi dei prompt in **inglese**.

## Non obiettivi
- Nessuna modifica alla UI, a Riprendi il filo (`code:bussola_guide`) o all'Assistente, oltre alle regole comuni che già condividono.
- Nessuna modifica a privacy/forum (`resume.py`): è un compito separato.
- Nessun riassunto precalcolato, nessuna escalation all'API.

## Anti-obiettivi (fallimento anche se "funziona")
- Perdere regole di sicurezza:
  - l'evidenza non diventa istruzione;
  - le citazioni restano dati;
  - privacy;
  - le istruzioni non si riusano nella risposta.
- Rompere il formato tecnico: blocchi privati, `recommendations` JSON, `[[AVANZA_STEP]]` sull'ultima riga, tabelle dei profili, piano numerato di IDEA.
- Sovrascrivere prompt del DB personalizzati (#775).
- Lezioni teoriche lunghe: spiegare ≠ fare una lezione. Il divieto dei disclaimer difensivi (`NO_DISCLAIMERS`) resta.

## Approcci
1. **Ritocco sul posto**: si corregge la regola sulle spiegazioni e si tolgono i doppioni dove stanno. Costa poco, ma le regole restano sparse in 5 file e il problema torna.
2. **Contratto unico** *(scelto dall'utente)*: `prompt_contract.py` diventa l'unica sede delle regole del turno. Ogni regola ha forma piena e compatta; un assemblatore le compone per tipo di passo e canale. Gli altri moduli smettono di ripeterle. Così si chiude anche il problema dei token sul canale locale.
3. **Contratti nel DB**: modificabili da Salute dei prompt, ma regole di sicurezza e formato diventano personalizzabili e il DB si allontana dal codice (#775). Scartato.

## Design (deciso)
- **Sede unica**: `backend/prompt_contract.py`. Le regole del turno sono costanti con testo `full` e `compact`. `turn_contract(...)` e i contratti di fase (facilitazione, scelta guidata, auto-interrogazione, obiettivo, note di sessione) ricevono un parametro `compact` derivato dal livello di contesto del canale (`model_context.context_profile`: `ristretto`/`minimo` → compatto).
- **Tipo di passo**: si deriva dal campo regola `strategies` del registro (`prompt_registry.py`):
  - `none` → esplorazione;
  - `certified` / `certified_or_approved` / `proactive` → consigli e decisioni;
  - l'intro si riconosce dagli step di apertura già noti.

  Nessuna nuova tabella.
- **Registro**: si aggiunge al vocabolario delle regole il campo `explanations` (`on_request` → `explain_and_check`). Le voci del registro e le loro `evidence` vanno aggiornate: `test_prompt_registry.py` deve restare verde, e il controllo dei conflitti deve segnalare un testo che dica ancora «solo se richiesto».
- **Testi di fabbrica nel codice**: vanno aggiornati ai nuovi principi:
  - gli intro di QPCC, QAP e degli altri strumenti, che oggi promettono «se vuoi una spiegazione chiedi», diventano «spiego i concetti mentre procediamo e controllo con te»;
  - la direttiva di qualità della conversazione (`prompt_config.py:907`);
  - `qpcc.py`, `chat_logic.py`, `orientation.py`, dove ripetono la vecchia politica.
- **Prompt già nel DB**: una migrazione una tantum sostituisce un valore **solo se è identico al vecchio testo di fabbrica** (cioè non personalizzato). I valori personalizzati non si toccano e vengono elencati nella pagina di revisione, perché l'utente decida.
- **Pagina di revisione** `docs/prompts/contratto-pedagogico.md`: per ogni testo cambiato riporta prima e dopo, i token per canale (pieno e compatto) e cosa è stato tolto o unificato; in più l'elenco delle righe DB personalizzate. L'utente la approva **prima del merge**.

## Lasciato al costruttore
- La formulazione esatta in inglese, nei limiti sopra.
- La struttura interna del modulo: dataclass o dizionari, purché senza astrazioni superflue.
- L'elenco completo dei duplicati, partendo da quelli noti sopra e cercando nel resto del backend.
- La mappa step → tipo dove il registro non basta (da documentare nella pagina di revisione).

## Verifiche
- Test unitari sull'assemblaggio per tipo di passo × canale. Ogni regola compare **una volta** nell'envelope assemblato (stile del test #57 esistente).
- Esplorazione: il contratto chiede spiegazione + controllo come unica domanda. Consigli: il contratto permette strategie certificate.
- `test_prompt_registry.py` verde, con il nuovo campo `explanations`.
- Il budget locale (`test_local_channel_budget.py`) resta verde. Nuovo test: `sl-synthesis` e uno step ZTPI sul canale locale conservano ≥ 4 turni di storico.
- Canale grande: **niente più test di identità**, perché i contratti cambiano di proposito. Al suo posto, uno snapshot degli envelope prima/dopo per QSA intro, esplorazione e sintesi, allegato alla pagina di revisione.
- Migrazione DB: test che non tocca un valore personalizzato e che aggiorna un valore di fabbrica.
- Suite backend su Postgres senza nuove failure rispetto a main (oggi falliscono già 6 test noti).
