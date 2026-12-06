# Lettura del messaggio e regole compatte — canale locale (#1134)

Data: 2026-12-05 · Branch `feat/local-message-reading` · Codice: `backend/decision_models.py`
(lettura), `backend/prompt_contract.py` (regole compatte), `backend/chat_preparation.py` (innesto).

**Da approvare prima di accendere in produzione.** Tutto vale **solo per il canale locale**
(Ollama, llama.cpp). Il canale grande (API) riceve prompt e istruzioni di sempre: le
istruzioni entrano solo nella forma compatta del `[TURN CONTRACT]`, che va ai soli livelli
a prompt corto (`ristretto`/`minimo`). Gli snapshot del canale grande
(`contratto-pedagogico/dopo-*.txt`) non cambiano; quelli locali sono
`contratto-pedagogico/locale-*.txt`.

## 1. Lettura del messaggio

- Accensione: `decision_message_reading` = `true` (default `false`). Modello:
  `decision_reading_model` (default `tev1:4b-q4_K_M`). Timeout: `decision_timeout_seconds`
  (default 2, condiviso con la scelta delle strategie).
- Una sola richiesta System One (`POST <ollama>/v1/systemone`) per turno, solo se risponde
  un modello locale e lo studente ha scritto qualcosa. Stato: `counselor_last_message`
  (ultimo messaggio del counselor, ultimi 600 caratteri) e `student_message`.
- Al massimo **3 istruzioni** per turno, in ordine di priorità: disagio > rifiuto >
  significato > consigli > genere. L'istruzione sul genere c'è sempre (o il genere, o le
  forme neutre), ma arriva ultima e cade se le altre tre sono già presenti.
- Se il modello non risponde (timeout, errore, risposta vuota): nessuna istruzione, turno
  come oggi.
- Log del turno: `message_reading` = `reading` (probabilità per domanda), `instructions`
  (chiavi scelte), `latency_ms`.

| Lettura | Domanda al decision model | Soglia | Istruzione (inglese, nel prompt) | Traduzione |
|---|---|---|---|---|
| `distress` | Does the student in `student_message` say they feel bad, anxious, afraid, stupid, sad or overwhelmed? | ≥ 0.5 | The student says they feel bad: first acknowledge how they feel, in one sentence. | Lo studente dice di stare male: prima di tutto riconosci come si sente, in una frase. |
| `refuses` | Does `student_message` refuse to talk about the topic or ask to skip it? | ≥ 0.5 | The student declines this topic: accept it without insisting, sum up in one sentence, then offer the next step or another topic. | Lo studente rifiuta il tema: accetta senza insistere, riassumi in una frase, poi proponi il passo successivo o un altro tema. |
| `meaning` | Does `student_message` ask what a word, a factor, a score or a phrase used by the counselor means? | ≥ 0.5 | The student asks what a term means: explain it in plain words with an everyday example, then ask if it is clear. | Lo studente chiede cosa vuol dire un termine: spiegalo con parole semplici e un esempio quotidiano, poi chiedi se è chiaro. |
| `advice` | Does `student_message` ask what to do in practice, or how to do something, to improve or solve a problem? | ≥ 0.5, solo se il passo **non** è di consigli (`step_kind` ≠ `advice`) | The student asks for practical advice: acknowledge the request and give at most one hint; real advice comes in its dedicated step. | Lo studente chiede consigli pratici: riconosci la richiesta e dai al massimo uno spunto; i consigli veri arrivano nel passo dedicato. |
| `gender` = f | When the student in `student_message` refers to themselves with gendered Italian forms (e.g. 'stanca'/'stanco', 'confusa'/'confuso'), which gender do they use? (Choice f / m / u) | p(f) ≥ 0.8 | The student uses feminine forms for themselves: use the feminine when addressing them. | Lo studente usa forme femminili per sé: rivolgiti a lei al femminile. |
| `gender` = m | stessa domanda | p(m) ≥ 0.8 | The student uses masculine forms for themselves: use the masculine when addressing them. | Lo studente usa forme maschili per sé: rivolgiti a lui al maschile. |
| `gender` incerto | stessa domanda | né f né m ≥ 0.8 | Address the student with gender-neutral wording; never slash forms such as 'pronto/a'. | Rivolgiti allo studente con forme neutre; mai forme con la barra come «pronto/a». |
| `move_on` | Does `student_message` ask to start, continue or move on to the next part? | — | nessuna (solo registrata nel log) | — |

Non usate (lo spike le aveva): `answers`, `minimal`.

Le istruzioni scelte vanno in coda al `[TURN CONTRACT]` compatto, una per riga.

### Tempi e pre-caricamento

- Misure (#1134): lettura a freddo ~10 s (ricarico del modello); a caldo 1,4-2,4 s con GPU
  contesa (counselor + `qwen3:0.6b` privacy + decision model), 0,05-0,3 s senza contesa.
  Il timeout di produzione è 2 s: a freddo la lettura salta sempre.
- Un solo decision model: `decision_model` (strategie) ha lo stesso default di
  `decision_reading_model` (`tev1:4b-q4_K_M`, 2,8 GB); restano configurabili a parte.
- Permanenza: ogni chiamata passa `keep_alive` = `decision_keep_alive` (default `30m`).
- Pre-caricamento: all'apertura di uno strumento con counselor locale e almeno una tra
  lettura e strategie accesa, `POST /api/chat/prewarm` lancia in sottofondo una domanda
  fittizia (`student_message` = «ok», nessun dato dello studente). Al massimo una volta
  ogni 60 s per modello; la pagina non aspetta; errori solo nel log debug.
- Opzione `local_counselor_prewarm` (default `false`): carica anche il modello Ollama del
  counselor. Con counselor diversi su modelli grandi i modelli si scacciano a vicenda.

## 2. Regole compatte (solo canale locale)

Le forme piene (canale grande) restano identiche.

| Regola | Prima (compatta) | Dopo (compatta) |
|---|---|---|
| `ONE_QUESTION` | At most ONE question per turn. | Max ~900 characters and ONE question per turn. |
| `NO_FORMULAS` | No rhetorical 'it is not X but Y' formulas. | No 'not X but Y' formulas, proverbs, quotations, sayings, attributed anecdotes or compliments. |
| Lingua (solo risposte in italiano) | Response language: it. | Response language: it. No English words. |
| Riga IDEA | … Preserve exact schema keys. At closure include an explicit ordered production plan grounded in the agreed map. | … Preserve exact schema keys. |

Traduzioni: «Al massimo ~900 caratteri e UNA domanda per turno.» · «Niente formule "non X ma
Y", proverbi, citazioni, detti, aneddoti attribuiti o complimenti.» · «Niente parole
inglesi.»

**Compensazione IDEA**: il contratto locale di IDEA era già a 998-999 token sul tetto di
1.000 (`test_local_contracts_stay_within_a_thousand_tokens`). Per far posto alle nuove regole
la forma compatta toglie la frase sul piano di chiusura, già detta nella riga precedente
(«provide the agreed production actions at closure»). La forma piena la conserva.

**Limite noto**: con la lettura accesa le istruzioni aggiungono fino a ~70 token al
contratto del turno; il tetto di 1.000 è verificato a lettura spenta.
