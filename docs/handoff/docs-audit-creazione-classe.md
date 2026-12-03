# Handoff — Audit creazione classe (#1084)

Agente: s10-audit-classe · Branch: docs/audit-creazione-classe · Task diario: c66163a2-a0d5-4b50-96ea-8092286cf48b · PR: in apertura
Aggiornato: 2026-12-03

## Stato
fatto — audit read-only consegnato; attesa review del Timoniere.

## Fatto
- `docs/audits/2026-12-03-creazione-classe.md`: flusso docente passo-passo con file:riga, 8 attriti, 6 proposte, domande al docente.
- Bug registrati nel Diario come sospetti (sync `not-linked`): `b8876005` errore creazione generico/non annunciato; `f4a95285` link invito vuoto senza stato.
- Nessuna modifica al codice applicativo.

## Verifiche
- `python3 -m pytest backend/tests/test_class_covers.py::test_student_group_image_url_model_and_create -q` → 1 passed.
- Non riprodotto con il docente né su istanza live: attriti dedotti dal codice.

## Prossimi passi
- Aprire/valutare la PR (non in bozza, `Refs #1084`), aggiungerla al Project 5.
- Far confermare al docente quale punto lo blocca, usando le domande in fondo all'audit.

## Blocchi e rischi
- Il report originale è generico; l'audit elenca ipotesi, non una causa confermata.
