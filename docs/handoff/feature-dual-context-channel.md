# Handoff — feature/dual-context-channel

## Stato
Implementazione completa; PR aperta. L'utente ha approvato in anticipo le varianti corte (2026-12-04): le proverà in produzione; pagina di revisione `docs/prompts/varianti-canale-locale.md`. Tutte le varianti sono in inglese (regola: prompt AI sempre in inglese).

## Fatto
- `context_profile` deduce il canale: `ollama`/`llamacpp` → locale → Ristretto + `compact`; altri → grande → Totale senza limiti (envelope identico). `model_context_channels` configurabile e validato; un `level` esplicito vince.
- 23 varianti corte di fabbrica ≤40% (`backend/prompt_short_variants.py`, `backend/prompts/ristretto/`), seed solo se mancanti (`main.py`), mai sopra righe esistenti o `__short`.
- Assistente (`routes/site_chat.py`) e Riprendi il filo (`orientation.py`) passano le varianti con `prompt_variants.level_envelopes`; l'Assistente riduce materiali, contesto privato e memoria ai tetti del livello.
- Admin: «Canale per modello» in Contesto per modello (6 lingue); `GET /admin/model-context-levels` → `channels`, `resolved`.
- Pagina di revisione generata da `scripts/render_local_variant_review.py` (test di allineamento).

## Verifiche
- Backend (Postgres di test sintetico): `test_context_channels`, `test_prompt_short_variants`, `test_local_channel_budget`, più la suite dei moduli toccati.
- Frontend: `npm test` 1008/1008, `npm run build` ok; `make guidance-check` ok.

## Prossimi passi
- Prova in produzione; eventuali ritocchi in Salute dei prompt (variante Ristretto) o nei file `backend/prompts/ristretto/*.md` (poi rigenerare la pagina).
- Dopo il merge e il deploy le righe `__level_ristretto` entrano al primo avvio; nessun passo sudo.

## Blocchi e rischi
- Valori DB personalizzati (≠ fabbrica): `counselorbot_chat_context`, `prompt_counselorbot_chat_*`, `prompt_qpcs_analysis`, `prompt_second_level`, `prompt_qsar_second_level`. Le varianti partono dalla fabbrica.
- Sintesi QSA (`sl-synthesis`) sul canale locale: ~9950/10000 token con storico realistico; lo storico chat viene scartato per far posto ai contratti di codice (TURN CONTRACT, GUIDED CHOICE, FACILITATION ~3100 token), che restano fuori dal perimetro delle varianti DB.
