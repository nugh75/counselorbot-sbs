# Handoff: piano di intervento CounselorBot

Data: 2026-11-29 | Baseline: `origin/main` (post-PR `#1068`)

Questo file riassume lo stato corrente; i vecchi handoff per branch restano nella
storia Git e in `docs/handoff/*.md`. Lo stato vivo del Timoniere è in
`docs/handoff/timoniere.md`.

## Fatto (28–29/11, tutto in produzione salvo pacchetti non web)
- Wave 1: `#911` test browser (4 lotti), `#1047` migrazione copertina classe,
  `#1052` link assegnazioni nella classe, `#1054` screenshot guida (`#83`).
- Orientamento: `#1027` condivisione chat/estratti col consiglio di classe,
  `#588` questionario RIASEC (O*NET IP Short Form, Developer License).
- **«Pensare il futuro»** (milestone `#52` chiusa): `#1063` percorso a 7 step,
  prompt, blocchi card/scenari, notice con note studente+docente; `#1064`
  interfaccia; `#1065` rimozione del vecchio Consiglio orientativo (tabella
  `orientation_recommendations` eliminata, autorizzato).
- Prompt (milestone `#1` chiusa): `#57` direttive comuni, `#58` compattazione,
  `#59` chiamate ausiliarie e `thread_guard_scope`, `#60` segnale di transizione
  breve (prove con Ollama locale).
- Profili (milestone `#10` chiusa): `#208` school-server, `#209` provider
  institute (review indipendente superata), `#210` app desktop come installer,
  `#212` pacchetto server di scuola (`deploy/school-server/`, Caddy TLS).

## Aperte (servono decisioni o azioni del proprietario)
- `#83`: prova con uno screen reader reale.
- `#505`: misure sul tunnel Cloudflare nominativo (serve il login del proprietario).
- `#404` → `#405`: benchmark OpenRouter (spesa da autorizzare).
- `#606`, `#604`, `#157`: backlog `future` (`#604` riguarda anche ai4auth).
- `#135`: firma del codice (certificati da decidere); `#9`: nome del prodotto.

## Note operative
- GitHub GraphQL a volte risponde 500: per PR e merge usare la REST API.
- Le CI lunghe (build desktop, `tests (postgres)` ~30 min) si possono saltare se
  i controlli rapidi e i test pertinenti del builder sono verdi; il controllo
  «documentation» sul singolo push di una correzione può fallire senza motivo
  reale: vale quello sulla PR intera.
- Test Python: `PYTHONPATH=. python3 -m pytest` (3.12), Postgres effimero.
