# Handoff feat/free-order-stages — F4 tappe libere (#1162)

## Stato
Implementazione F4 completa, dietro interruttore `stage_choice_ui` spento di default.
Test backend/frontend verdi; docs aggiornate. Pronta per commit/PR.

## Fatto
- `backend/stage_layout.py`: `free_stage_ids`, `is_free_order`, `stage_kind`,
  `stage_progress` (copertura dai log dello studente, approfondimenti esclusi).
  Blocco libero solo QSA (6 aree) e QSAr (5) — D9a; letture profilo fisse (D5a);
  elenco nel codice (D7a).
- `backend/routes/chat.py`: `free_order` per passo e `stage_choice_ui` in
  `/qsa/guided-ui-texts`; `GET /guided/progress` solo proprietario (403 altrimenti).
- `frontend/src/lib/guided-navigation.ts`: `nextTargets` (`next|choose|synthesis`).
- `GuidedChatInterface.tsx`: selettore a fine tappa libera, conferma prima della
  sintesi con le mancanti, pannello raggruppato (apertura / «Scegli tu l'ordine» /
  «Alla fine»), spunte da `/guided/progress` alla ricarica. Spento = UI di oggi.
- Testi in 6 lingue; guida funzionalità aggiornata.

## Verifiche
- `pytest backend/tests/test_stage_layout.py` → 10 passed (Postgres usa e getta).
- `pytest backend/tests/test_smoke.py -k guided` → 13 passed.
- `node --test src/lib/guided-navigation.test.ts` → 5 passed.
- `npm run i18n:check` ok; `npm run lint` 0 errori; `npx tsc --noEmit` ok
  (dopo `npx next typegen`, che genera il gitignored `next-env.d.ts`).
- `make guidance-check` ok.

## Prossimi passi
1. Commit atomici + PR non in bozza, milestone «Tappe a scelta e niente rilancio».
2. F5 (`stage_choice` counselor) e F6 (`stage_coverage`) dopo questa fetta.

## Blocchi e rischi
- Interruttore spento: comportamento identico a oggi (percorsi lineari invariati).
- Nessuna migrazione; snapshot e schema `guided_navigation` invariati.
- Con `stage_choice_ui` acceso il server deve avere la config impostata dall'admin.

## Bug non registrati
Nessuno.
