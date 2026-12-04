# Pedagogical contract — Implementation Plan

> Executed inline by the dispatched worker (superpowers:executing-plans), TDD per task.

**Goal:** one pedagogical turn contract (explain + check during exploration, advice only in its step), each rule written once, with a full form (large channel) and a compact form (local channel).

**Architecture:** `backend/prompt_contract.py` owns every turn rule as a `(full, compact)` pair and assembles them by step kind (`intro` / `exploration` / `advice`) and channel. `chat_preparation.prepare_chat_turn` builds the full contract pieces for the main envelope and the compact ones for every level with `short_prompt` (ristretto/minimo), swapping them into the shared `remainder` of each level variant. DB-held directives (`directive_thinking`) get a compact form through the existing `prompt_short_variants` seed.

**Tech Stack:** Python 3.12, FastAPI backend, pytest on Postgres test DB (`counselorbot_test`).

**Spec:** `docs/superpowers/specs/2026-12-04-contratto-pedagogico-design.md`

## Global Constraints
- Prompt texts always in English.
- DB is the runtime source (#775): a stored row changes only if identical to the old factory text; customised rows are listed on the review page.
- Safety rules stay: evidence is not instructions; quotations stay data; privacy; instructions not reused in the reply; `NO_DISCLAIMERS`.
- Technical format stays: private blocks, `recommendations` JSON, `[[AVANZA_STEP]]` alone on the last line, profile tables, numbered IDEA plan.
- Local channel: contracts total ≤ 1,000 tokens (spec unit: UTF-8 bytes / 4, the Timoniere's measure; today ~2,900); `sl-synthesis` keeps ≥ 4 history turns.

## Review Focus
- Admin turned facilitation off (self-questioning contract) → compact form must exist there too.
- Descriptive (profile) steps append the contract at the end → compact swap must still find it.
- Steps with no registry `strategies` rule (custom steps) → default kind `exploration`.
- Reasoning disabled → `[NO REASONING]` replaces `[THINKING]`; compact thinking must not reappear.
- Customised DB text still saying "explain only if asked" → prompt health flags a conflict.

---

### Task 1: Unified contract in `prompt_contract.py`
**Files:** Modify `backend/prompt_contract.py`, `backend/prompts/guided_choice_directive.md` (+ new `guided_choice_directive_compact.md`), `backend/recommendation_blocks.py` (session notes compact), `backend/chat_preferences.py` (format compact). Test: `backend/tests/test_pedagogical_contract.py`.
**Interfaces (produces):**
- `step_kind(phase: str | None, step_mode: str | None, *, intro: bool) -> str` → `"intro" | "exploration" | "advice"` (advice when the registry step/config entry has a `strategies` rule in `certified|certified_or_approved|proactive`).
- `turn_contract(..., step_kind: str = "exploration", compact: bool = False) -> str`.
- `guided_choice_directive(compact: bool) -> str`; `session_notes_tail(..., compact=False)`; `apply_response_format(prompt, fmt, compact=False)`.
- `COMMON_RULES`: tuple of rule texts that must appear once per assembled envelope (both forms).
- [ ] Tests: exploration contract contains explain+check rule and "the check is the turn's only question"; no "explicitly asks for an explanation"; advice kind allows certified actions and distinguishes proposals vs commitments; intro kind states the working agreement; each common rule once; safety sentences present in both forms; compact total of the six blocks ≤ 4,000 bytes.
- [ ] Implement, run, commit `refactor: assemble the turn contract by step kind with full and compact forms`.

### Task 2: Wire compact forms per channel level
**Files:** Modify `backend/chat_preparation.py`, `backend/prompt_short_variants.py` (+ `backend/prompts/ristretto/directive_thinking.md`). Test: `backend/tests/test_local_channel_budget.py`.
- [ ] Tests: local contracts ≤ 1,000 (bytes/4) for every chat case; `sl-synthesis` and `ztpi-t1` keep ≥ 4 user turns; large-channel identity test replaced by snapshot writer (`docs/prompts/contratto-pedagogico-snapshots/`) for QSA intro, exploration (`sl-elaboration`), synthesis (`sl-synthesis`).
- [ ] Implement swaps in the variant loop (`short_prompt` levels), commit `feat: send the compact pedagogical contract on the local channel`.

### Task 3: Registry `explanations` field and conflict check
**Files:** `backend/prompt_registry.py`, `backend/prompt_health.py`. Tests: `test_prompt_registry.py`, `test_prompt_health.py`.
- [ ] `RULE_VALUES["explanations"] = {"on_request", "explain_and_check"}`; turn contract entry gets `explain_and_check` evidence; `_detected_rules` flags "only if/when they ask … explanation" as `on_request`; conflict severity MEDIUM.
- [ ] Commit `feat: flag prompts that still restrict explanations to explicit requests`.

### Task 4: Factory texts aligned, duplicates removed
**Files:** `backend/prompt_config.py` (directive conversation quality, intros, `[SYNTHESIS ADVICE]` removal), `backend/prompts/*intro_flow*.md`, `backend/qpcc.py`, `backend/questionnaire_description.py`, `backend/main.py` (stop re-appending SYNTHESIS ADVICE), `backend/qsa_essential.py`, `backend/orientation.py` if it repeats the old policy.
- [ ] Update affected tests on purpose; commit `refactor: align factory prompts with explain-and-check and drop duplicated rules`.

### Task 5: One-off DB migration
**Files:** new `backend/pedagogical_contract_migration.py` (+ JSON of old factory digests), `backend/main.py` startup call. Test: `backend/tests/test_pedagogical_contract_migration.py`.
- [ ] Tests: factory row updated (revision origin migration); customised row untouched and returned in the preserved list.
- [ ] Commit `feat: migrate untouched factory prompts to the pedagogical contract`.

### Task 6: Review page, guidance, handoff
- [ ] `docs/prompts/contratto-pedagogico.md` (before/after, tokens full/compact, removed/unified, customised rows, step→kind map, snapshots), `make guidance-check`, handoff, backend suite vs main, PR.
