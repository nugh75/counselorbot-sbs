# Handoff — Terminologia dei prompt nel DB (S12)

Branch: `fix/prompt-terminologia-futuro` (da `origin/main`). PR non in bozza, non mergiata.

## Stato
Fase 1 completa: default di fabbrica, seed e prompt in `backend/` allineati; test verdi; commit fatti.
Fase 2 completa in sola lettura: righe del DB di produzione elencate e piano `prompt_updates` in dry-run pronto.
Nulla è stato applicato al DB di produzione.

## Fatto
- `fix: align future factory prompts with the new terminology` (#1081/#1082): «Pensare al futuro» e
  «tre possibili visioni» in prompt, etichette passo 5 e descrizioni strumento, in sei lingue.
- `fix: align test student profile prompt terminology` (#1080): blocco profilo simulato e avvisi
  `SIMULATION` usano «Profilo studente di prova».
- Bug registrato (confermato) fuori scope: `frontend/src/lib/i18n-class-settings.ts:183` mantiene
  l'etichetta tab classe «Pensare il futuro» (e il tedesco «Über die Zukunft nachdenken»).

## Verifiche
- `test_futuro.py` + `test_practice_notebooks.py`: 38 passed (Postgres di test su :5435).
- `test_prompt_registry/files/factory_alignment/health/updates`: 54 passed.

## Righe DB di produzione con vecchia terminologia
Aggiornabili con `prompt_updates` (10, tutte di fabbrica, hash verificati):
- `configs.value`: `prompt_futuro_summary`, `text_futuro_questions_intro`, `text_futuro_conclusion`
- `guided_steps.prompt`: `futuro-patto`, `futuro-accende`, `futuro-sguardo`, `futuro-riconosco`,
  `futuro-mondo`, `futuro-scenari`, `futuro-passo`

Non coperti da `prompt_updates` (aggiornamento separato, sempre da autorizzare):
- `guided_steps` `futuro-scenari.label` = `5. Tre futuri possibili` -> `5. Tre possibili visioni`
- `guided_steps` `futuro-scenari.label_i18n` = `{en: 5. Three possible futures, es: 5. Tres futuros posibles, fr: 5. Trois avenirs possibles, de: 5. Drei mögliche Zukünfte, sv: 5. Tre möjliga framtider}`
- `configs.description`: `prompt_futuro_interview`, `prompt_futuro_summary` (descrizioni vecchie)
- `configs.description` dei marker interni `skills_futuro_v1`, `counselor_scope_futuro_v1`
Nessuna riga con status amministratore/personalizzato contiene la vecchia terminologia.
Nel DB non compaiono vecchie denominazioni del profilo studente di prova.

## Piano dry-run e comando di applicazione
Piano fuori dal repository (chmod 600):
`/home/nugh75/.cache/counselorbot-prompt-audit/s12-terminologia-futuro/prompt-update-plan.json`
Contiene 10 cambi con `before`, `after` e `expected_hash`; tutti gli hash corrispondono ai valori
correnti e gli `after` coincidono con i nuovi default di fabbrica (verifica dry-run: OK).
```bash
docker cp /home/nugh75/.cache/counselorbot-prompt-audit/s12-terminologia-futuro/prompt-update-plan.json \
  counselorbot_backend:/tmp/s12-prompt-plan.json
docker exec counselorbot_backend python -m backend.prompt_updates apply /tmp/s12-prompt-plan.json
```
Il comando va eseguito solo dopo autorizzazione esplicita del Timoniere; `apply` è atomico e
registra le revisioni. Piano di rollback: stesso file con `prompt_updates rollback`.

## Prossimi passi e rischi
- Revisione/merge della PR; poi applicare il piano e, in un passaggio approvato a parte, label/i18n/descrizioni.
- `prompt_updates` interrompe tutto se una riga cambia prima dell'apply (controllo hash).
- Fino all'aggiornamento esplicito, le etichette passo/descrizioni del DB restano con la vecchia dicitura.
