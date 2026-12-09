# Handoff — F2 `no_follow_up` (issue #1160)

## Stato
Completo dietro interruttore spento di default (backend e collegamento frontend).
Resta la misura §8 sull'istanza di test prima della promozione.

## Fatto
- `backend/experimental_directives.py`: chiave `no_follow_up` registrata (testo
  vuoto, letta dal contratto; non appesa come direttiva).
- `backend/prompt_contract.py`: `EXPLAIN_NO_CHECK`, `[QUESTION BUDGET]` +
  `question_budget(entry, compact)`, parametri `no_follow_up`/`step_entry` di
  `turn_contract`. Accordi (`-patto`, intro) e consigli restano invariati;
  il blocco è l'ultimo del contratto.
- `backend/chat_preparation.py`: legge la chiave e passa `is_step_entry`.
  Prompt di passo personalizzati nel DB mai riscritti.
- `backend/routes/chat.py`: `no_follow_up` esposto da `/qsa/guided-ui-texts`.
- `frontend`: `interviewQuickReplies(..., noFollowUp)` per QSA/QSAr/ZTPI/QPCS;
  `GuidedChatInterface` legge `data.no_follow_up` e lo passa (spento = identico).
- `backend/tests/test_no_follow_up.py`: spenta = byte-identico su tutti gli
  strumenti di `ALL_STEP_LISTS`; apertura conserva la domanda; turni successivi
  la vietano; accordi/consigli invariati; prompt custom intatto; variante
  compatta; endpoint espone il flag.
- Guida funzionalità e questo handoff.

## Verifiche
- `pytest backend/tests/test_no_follow_up.py` → 101 passati (Postgres usa e getta).
- `test_smoke` (route, guided-ui-texts), `test_stage_layout`, registry e
  one-question verdi. `test_chat_preparation.py::test_live_audit_fallback_receives_original_history`
  fallisce in questo ambiente (PII/modello locale) identico su `origin/main`.
- Frontend: `npm run test:ci` 1110/1110; `npm run lint` 0 errori;
  `npx tsc --noEmit` segnala solo i `.png` di `guide-images.ts` (manca
  `next-env.d.ts` generato), nessun errore nei file toccati.
- `make guidance-check` verde.

## Prossimi passi
- Misura §8 (chat gemelle, soglia ≤20% di domande finali nei turni non
  d'apertura) sull'istanza di test; verdetto nel diario esperimenti.
- Se positiva: F8 promozione dei testi di fabbrica.

## Blocchi e rischi
- Modelli locali non disponibili qui: la misura §8 va fatta sull'istanza di test.
- Il blocco vince finché resta dopo il mandato dello step e nel contratto finale;
  il frontend collegato evita che una tappa senza domanda lasci lo studente fermo.
