# Handoff — promozione dei prompt test → produzione (#1208)

## Stato
Pronto per revisione: PR aperta verso `main`, non unita. Nessun database reale
toccato, nessun deploy, Dockerfile invariato.

## Fatto
- Motore `scripts/prompt_changes.py`: legge un piano JSON, prova a secco di
  default (già nuovo / da cambiare / MANCANTE, MANCANTE blocca), `--apply` in una
  transazione dopo aver scritto la copia di ritorno datata, `--revert <copia>`
  (da ripristinare / già ripristinato / CAMBIATO DOPO, che blocca).
- Primo piano `scripts/prompt_changes/2026-12-11-una-domanda.json`: tabella #1201
  generata dal vecchio `single_question_prompts.py` (rimosso), testi identici.
- `scripts/prompt-change.sh <container> …`: `docker cp` del motore e del piano in
  `/tmp` del container, esecuzione con `-w /app`, copia di ritorno riportata in
  `prompt-change-backups/` (gitignorato), pulizia. Stesso comando test/produzione.
- Procedura `docs/operations/prompt-promotion.md`, rimandi da test-instance,
  conversation-simulation, CONTEXT.md e handoff #1201.

## Verifiche
- `DATABASE_URL=postgresql://postgres:test@127.0.0.1:55441/counselorbot_test
  python3 -m pytest backend/tests/test_prompt_changes_script.py -q` → 11 passed
  (Postgres usa e getta `postgres:16-alpine` su 55441, poi rimosso). Copre
  dry-run, apply + copia, idempotenza, MANCANTE, variante QPCC, riga assente,
  revert, revert bloccato, CLI, wrapper end-to-end con `docker` finto.
- `bash -n scripts/prompt-change.sh`; `make guidance-check` → allineata.
- shellcheck non installato: non eseguito.

## Prossimi passi
- Revisione del Timoniere; poi #1201 si applica con la nuova procedura
  (prova a secco su `counselorbot_test_backend` per primo).

## Blocchi e rischi
- Dopo un ritorno il prompt risulta di proprietà admin (come il ripristino dal
  pannello): le migrazioni d'avvio non lo riscrivono.
- La copia di ritorno sta nel checkout da cui si lancia: non cancellarla.
