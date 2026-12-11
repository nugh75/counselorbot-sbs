# Promuovere un prompt dal test alla produzione (#1208)

Una modifica ai prompt salvati nel database (righe `configs`, passi guidati,
persone dei counselor) passa dal test alla produzione sempre allo stesso modo:
un **piano** versionato nel repository, provato a secco, applicato prima sul
test e solo dopo l'ok scritto dell'utente sulla produzione, con una **copia di
ritorno** per tornare indietro.

## Pezzi

| Cosa | Dove |
|---|---|
| Piano: per ogni prompt (`scope` + `key`) la frase vecchia (o le sue varianti) e la frase nuova | `scripts/prompt_changes/<data>-<nome>.json` |
| Motore: prova a secco, applicazione in una transazione, ritorno indietro | `scripts/prompt_changes.py` |
| Lancio dall'host dentro il container | `scripts/prompt-change.sh <container> …` |
| Copie di ritorno (fuori da Git) | `prompt-change-backups/` nel checkout da cui si lancia `prompt-change.sh` |
| Test (Postgres usa e getta) | `backend/tests/test_prompt_changes_script.py` |

L'immagine del backend non contiene `scripts/`: `prompt-change.sh` copia il motore
e il piano in una cartella temporanea del container, li esegue con il database
del container e poi li cancella. Il comando è lo stesso per i due ambienti, cambia
solo il nome del container:

- test: `counselorbot_test_backend`
- produzione: `counselorbot_backend`

Stati stampati per ogni prompt: **già nuovo**, **da cambiare**, **MANCANTE**
(né la frase vecchia né la nuova: per esempio un prompt personalizzato a mano).
Un solo MANCANTE ferma tutto: nessuna scrittura.

Formato del piano (il primo è `2026-12-11-una-domanda.json`, #1201):

```json
{"id": "2026-12-11-una-domanda", "issue": 1201, "note": "#1201 …",
 "changes": [{"scope": "config", "key": "prompt_factor", "label": "…",
              "before": ["frase vecchia", "variante"], "after": "frase nuova"}]}
```

`scope` è `config`, `guided_step` o `counselor_persona`. Il piano non si modifica
dopo l'applicazione: una correzione è un piano nuovo.

## Procedura

1. **Prova a secco sul test.**
   `scripts/prompt-change.sh counselorbot_test_backend scripts/prompt_changes/<piano>.json`
   Tutto deve essere «da cambiare» o «già nuovo». Un MANCANTE si risolve
   correggendo il piano (nuova variante della frase), non a mano nel database.
2. **Applica sul test.** Stesso comando con `--apply`. Prima di scrivere salva i
   testi precedenti e stampa il comando esatto per tornare indietro.
3. **Misura** sul test, come previsto dall'esperimento
   (`docs/operations/conversation-simulation.md`).
4. **Decisione scritta** nel campo `esito` dell'esperimento (promossa, archiviata,
   da ripetere), con il motivo in una riga.
5. **Prova a secco sulla produzione**, solo se promossa:
   `scripts/prompt-change.sh counselorbot_backend scripts/prompt_changes/<piano>.json`
   L'uscita completa si mostra all'utente.
6. **Ok scritto dell'utente** sulla prova a secco della produzione. Senza, ci si ferma.
7. **Applica sulla produzione** (lo fa il Timoniere): stesso comando con `--apply`.
   Conservare la copia di ritorno stampata.
8. **Verifica**: rilanciare la prova a secco sulla produzione, deve dire «già
   nuovo» per ogni prompt; aprire una chat dello strumento toccato.
9. **Registra**: data, PR del piano e nome della copia di ritorno in
   `esito.produzione` dell'esperimento.

## Tornare indietro

```sh
scripts/prompt-change.sh <container> --revert prompt-change-backups/<piano>-<data>.json          # prova a secco
scripts/prompt-change.sh <container> --revert prompt-change-backups/<piano>-<data>.json --apply  # ritorno
```

Per ogni prompt: **da ripristinare** (ha ancora il testo scritto dal piano),
**già ripristinato**, oppure **CAMBIATO DOPO** (qualcuno l'ha modificato dopo il
piano): in quel caso il ritorno si ferma e non scrive nulla; si decide a mano dal
pannello admin (cronologia del prompt).

Ogni applicazione e ogni ritorno lasciano anche una revisione in `prompt_revisions`
(autore `prompt_changes`, nota del piano o «ritorno indietro: …»), visibile nella
cronologia del prompt nel pannello admin: è la seconda copia se il file di ritorno
va perso. Dopo un ritorno il prompt risulta personalizzato dall'admin, come dopo
un ripristino dal pannello.

## Limiti

- Mai provare il motore su un database reale dal repository: i test usano un
  Postgres usa e getta (`docs/operations/dual-db-ci.md`).
- La copia di ritorno sta sulla macchina da cui si lancia: non cancellarla finché
  la modifica non è consolidata.
