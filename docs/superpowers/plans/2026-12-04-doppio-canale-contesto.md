# Doppio canale di contesto — Implementation Plan

> **For agentic workers:** executed natively by the s13-dual-channel worker (Orca task 300a9e32). Steps use checkbox syntax.

**Goal:** local providers (`ollama`, `llamacpp`) get the existing `ristretto` context level and short prompt variants by default; every other provider keeps today's envelope byte for byte.

**Architecture:** `context_profile()` derives a channel from the provider when the model profile names no `level`; the channel maps to a level through `model_context_channels` (default `{"locale": "ristretto", "grande": "totale"}`). Short texts are factory seeds stored as the existing `<key>__level_ristretto` Config rows, inserted only when missing. The Assistente builds a per-level variant envelope through the existing `context_data["variants"]` hook of `fit_context`.

**Tech Stack:** FastAPI, SQLAlchemy/Postgres, pytest; Next.js admin panel.

**Spec:** `docs/superpowers/specs/2026-12-04-doppio-canale-contesto-design.md`

## Global Constraints
- Large channel: system, message and history identical to today (non-regression test).
- Short variants ≤ 40% of the factory text; keep role, safety, format and content rules; seeded only if missing; never overwrite DB values (#775); legacy `__short` rows win (no seed over them).
- No automatic escalation to an API, no precomputed summaries.
- Local budget: `input_tokens` 10000 of the production local profile (`compact:true, context_tokens:16384`).

## Review Focus
- Explicit per-model `level` in `model_context_profiles` must still win over the channel.
- `level: "totale"` assigned to the large channel must not attach limits (report/envelope unchanged).
- Fallback local → API re-fits the original envelope (no short prompt leaks to the API).
- An admin-emptied variant row (`""`) stays empty: the seed must not refill it.
- A channel mapped to a level that does not exist is rejected on save.

---

### Task 1: Channel resolution in `context_profile`
**Files:** `backend/model_context.py`, `backend/routes/admin.py` (save validation + endpoint), test `backend/tests/test_context_channels.py`, update `backend/tests/test_context_levels.py` (ollama now ristretto).
- Produces: `LOCAL_PROVIDERS = {"ollama", "llamacpp"}`, `DEFAULT_CONTEXT_CHANNELS`, `context_channels(config) -> dict`, `context_profile(...)["channel"]`.
- Tests: ollama/llamacpp unassigned → level `ristretto`, compact true; openrouter/deepseek/gemini → `channel=grande`, no `limits`; explicit profile level wins; `compact:false` explicit respected; invalid `model_context_channels` rejected; fit_context of the large channel equals the pre-change output.

### Task 2: Short variants as factory seeds
**Files:** `backend/prompt_short_variants.py` (key → short text, built from factory constants / `backend/prompts/ristretto/*.md`), `backend/main.py` seed block, test `backend/tests/test_prompt_short_variants.py`.
- Produces: `SHORT_PROMPT_VARIANTS: dict[str, str]`, `seed_short_prompt_variants(db, existing) -> bool`.
- Tests: every key is a factory config key ≥ ~2000 chars; each short ≤ 40% of factory; sentinels/placeholders of the factory kept; seed inserts only missing rows, skips keys with legacy `__short`, never changes an existing row (also empty).

### Task 3: Assistente lean envelope
**Files:** `backend/routes/site_chat.py`, test in `backend/tests/test_local_channel_budget.py`.
- For every non-`totale` level: system from `level_config(config, level)`, materials capped at `knowledge_tokens*3` chars, student context at `profile_tokens*3`, memory at 1500 chars; set `ai_service.context_data` with `variants`.

### Task 4: Budget measurement
**Files:** `backend/tests/test_local_channel_budget.py`.
- QSA, ZTPI, Idea, free chat (prepare_chat_turn), Riprendi il filo (orientation.prepare_turn), Assistente: realistic profile/notebook/history/knowledge; local profile from production config; assert `report["input_tokens"] < 10000`; large channel identical.

### Task 5: Transparency + review doc + docs
**Files:** `frontend/src/components/admin/ModelContextSettings.tsx` (+ i18n, test), `scripts/render_local_variant_review.py` → `docs/prompts/varianti-canale-locale.md`, `docs-counselorbot/funzionalita-counselorbot.md`, `CONTEXT.md`, handoff.
- Endpoint `/admin/model-context-levels` adds `channels` and `resolved` (`{provider/model: {channel, level}}` for active counselors and profiles); panel lists them read-only.
