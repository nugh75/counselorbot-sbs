# Handoff — #59 chiamate ausiliarie

Branch `perf/auxiliary-model-calls-59` (da `origin/main` con #57 e #58). PR da aprire, non mergiata.

## Stato

- [x] Misura separata delle 4 categorie con client finto (`backend/tests/test_auxiliary_calls_59.py`).
- [x] Report `docs/prompting/auxiliary-calls-59.md` (tabella chiamate/token 12 strumenti × 6 lingue).
- [x] Router deterministico: un solo candidato o gruppo entro il limite non chiama il modello.
- [x] Politica `thread_guard_scope` (always default / selected / never) in `Config`, esposta da `GET/PUT /admin/thread-guard`; default invariato.
- [x] Guida `funzionalita-counselorbot.md` aggiornata.
- [ ] PR REST + `gh project item-add 5`, notifica Diario.

## Misure chiave (per lingua, 101 turni d'ingresso)

- Main: 1 chiamata, ~651.5k token ingresso, 1616 uscita (6 lingue).
- Controllo: 1 chiamata, 127372 ingresso, 5151 uscita; ~1261 token/turno.
- Router: 0 chiamate nella configurazione di serie.
- Riduzione sintesi: 9 chiamate per ~68k caratteri; solo nei 12 turni di sintesi per lingua.
- Proposta non applicata: controllo solo su sintesi → 101→12 chiamate per lingua.

## Verifiche

Postgres effimero `s14-59-pg` (porta 18599), `env -u OLLAMA_BASE_URL -u OLLAMA_HOST`:
`test_auxiliary_calls_59.py` (3 passed), `test_skills_router.py` (12), `test_thread_guard.py` (76).
Due test del guardiano falliscono solo con `OLLAMA_BASE_URL` dell'host: preesistenti d'ambiente.

## Prossimo passo

Aprire PR (corpo italiano), aggiungere al project 5, notificare. Deploy e prompt operativi restano separati.
