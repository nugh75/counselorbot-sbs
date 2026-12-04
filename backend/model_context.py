"""Deterministic context budgets, independent of the transport/provider.

Profiles describe tested deployment limits, not guesses based on model size.
The estimate is deliberately conservative; it is not a model tokenizer.
Essential instructions, current input and structured artifacts are never sliced.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import replace

from .platform_guidance import REFERENCE_END, REFERENCE_START


class ContextCapacityError(ValueError):
    pass


DEFAULT_CONTEXT_LEVELS = {
    "totale": {"label": "Totale", "directives_tokens": None, "persona_tokens": None,
               "profile_tokens": None, "knowledge_tokens": None, "knowledge_top_n": None,
               "history_turns": None, "meta": True, "short_prompt": False},
    "ristretto": {"label": "Ristretto", "directives_tokens": None, "persona_tokens": 400,
                  "profile_tokens": 1200, "knowledge_tokens": 1800, "knowledge_top_n": 3,
                  "history_turns": 4, "meta": False, "short_prompt": True},
    "minimo": {"label": "Minimo", "directives_tokens": None, "persona_tokens": 200,
               "profile_tokens": 600, "knowledge_tokens": 900, "knowledge_top_n": 1,
               "history_turns": 2, "meta": False, "short_prompt": True},
}


# Local runtimes run on a small window; every other provider is a large API.
LOCAL_PROVIDERS = frozenset({"ollama", "llamacpp"})
DEFAULT_CONTEXT_CHANNELS = {"locale": "ristretto", "grande": "totale"}
# Local reasoning yields to the answer and the essential context: capped by
# `local_reasoning_max_tokens`, switched off when less than this remains.
DEFAULT_LOCAL_REASONING_MAX_TOKENS = 2048
LOCAL_REASONING_MIN_TOKENS = 512


def context_channels(config: dict) -> dict:
    raw = config.get("model_context_channels")
    if isinstance(raw, str):
        return json.loads(raw) if raw.strip() else DEFAULT_CONTEXT_CHANNELS
    return raw or DEFAULT_CONTEXT_CHANNELS


def context_levels(config: dict) -> dict:
    raw = config.get("model_context_levels")
    if isinstance(raw, str):
        return json.loads(raw) if raw.strip() else DEFAULT_CONTEXT_LEVELS
    return raw or DEFAULT_CONTEXT_LEVELS


def validate_context_levels(value: str) -> None:
    levels = json.loads(value)
    if not isinstance(levels, dict) or not levels or len(levels) > 50:
        raise ValueError("Configura da 1 a 50 livelli di contesto.")
    fields = set(DEFAULT_CONTEXT_LEVELS["totale"])
    for name, level in levels.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(level, dict) or set(level) != fields:
            raise ValueError("Ogni livello richiede nome, label e tutti i limiti dei blocchi.")
        if not isinstance(level["label"], str) or not level["label"].strip():
            raise ValueError("Il nome visibile del livello è obbligatorio.")
        for field in fields - {"label", "meta", "short_prompt"}:
            limit = 2000000 if field.endswith("_tokens") else 1000
            if level[field] is not None and (type(level[field]) is not int or not 0 <= level[field] <= limit):
                raise ValueError(f"{field}: usa null oppure un intero tra 0 e {limit}.")
        if any(type(level[field]) is not bool for field in ("meta", "short_prompt")):
            raise ValueError("meta e short_prompt devono essere booleani.")


def validate_routing_config(key: str, value: str) -> None:
    if key == "model_context_levels":
        validate_context_levels(value)
    elif key == "model_context_channels":
        channels = json.loads(value)
        if (not isinstance(channels, dict) or set(channels) != set(DEFAULT_CONTEXT_CHANNELS)
                or any(not isinstance(level, str) or not level.strip() for level in channels.values())):
            raise ValueError("Indica il livello di entrambi i canali: locale e grande.")
    elif key == "local_reasoning_max_tokens":
        if not 0 <= int(value) <= 32768:
            raise ValueError("Il tetto del ragionamento locale deve essere tra 0 e 32768 token.")
    elif key == "ai_timeout_seconds":
        if not 10 <= int(value) <= 600:
            raise ValueError("Il timeout deve essere compreso tra 10 e 600 secondi.")
    elif key == "ai_fallback_targets":
        from .ai_service import OPENAI_COMPAT_PROVIDERS
        providers = {"openai", "anthropic", "gemini", "mistral", "openrouter", "ollama", "llamacpp", *OPENAI_COMPAT_PROVIDERS}
        targets = json.loads(value)
        if not isinstance(targets, list) or len(targets) > 3:
            raise ValueError("Configura una lista JSON con al massimo tre ripieghi.")
        for target in targets:
            if (not isinstance(target, dict) or set(target) != {"provider", "model"}
                    or target["provider"] not in providers or not isinstance(target["model"], str)
                    or not target["model"].strip()):
                raise ValueError("Ogni ripiego richiede provider e model validi.")
    elif key == "model_context_profiles":
        profiles = json.loads(value)
        if not isinstance(profiles, dict):
            raise ValueError("I profili devono essere un oggetto JSON indicizzato per provider/modello.")
        for name, profile in profiles.items():
            if not re.fullmatch(r"[^/\s]+/\S+", name) or not isinstance(profile, dict) or set(profile) - {"context_tokens", "input_tokens", "compact", "level"}:
                raise ValueError("Profilo non valido: usa context_tokens, input_tokens, compact e level.")
            if "level" in profile and (not isinstance(profile["level"], str) or not profile["level"].strip()):
                raise ValueError("level deve essere il nome di un livello configurato.")
            for field in ("context_tokens", "input_tokens"):
                if field in profile and (type(profile[field]) is not int or not 1024 <= profile[field] <= 2000000):
                    raise ValueError(f"{field} deve essere un intero tra 1024 e 2000000.")
            if "compact" in profile and type(profile["compact"]) is not bool:
                raise ValueError("compact deve essere true o false.")


def estimate_tokens(text: str) -> int:
    return math.ceil(len((text or "").encode("utf-8")) / 3) + 8


def context_profile(config: dict, provider: str, model: str) -> dict:
    raw = config.get("model_context_profiles", "{}")
    profiles = json.loads(raw) if isinstance(raw, str) else raw
    profile = (profiles or {}).get(f"{provider}/{model}", {})
    # An unknown remote window remains unknown: do not advertise a guessed limit.
    window = profile.get("context_tokens")
    if window is None and provider == "ollama":
        window = int(config.get("ollama_num_ctx") or 16384)
    if provider == "openrouter":
        from .openrouter_capabilities import capability_for
        capability = capability_for(model)
        if capability is not None and capability.context_length:
            window = min(int(window), capability.context_length) if window else capability.context_length
    channel = "locale" if provider in LOCAL_PROVIDERS else "grande"
    result = {
        "context_tokens": int(window) if window else None,
        "input_tokens": int(profile["input_tokens"]) if profile.get("input_tokens") else None,
        # The lean default belongs to the channel; an explicit level keeps its own.
        "compact": bool(profile.get("compact", channel == "locale" and not profile.get("level"))),
        "channel": channel,
    }
    # An explicit per-model level wins; otherwise the channel decides. The
    # large channel's default (totale) attaches nothing: today's envelope.
    levels = context_levels(config)
    if profile.get("level"):
        if profile["level"] not in levels:
            raise ContextCapacityError("Il livello assegnato al modello non esiste più: aggiorna l'assegnazione.")
        result.update(level=profile["level"], limits=dict(levels[profile["level"]]))
        return result
    # A channel level missing from custom levels keeps today's unassigned envelope.
    level = context_channels(config).get(channel)
    if level != "totale" and level in levels:
        result.update(level=level, limits=dict(levels[level]))
    return result


def validate_output_capacity(plan) -> None:
    """Reject incompatible output before dispatch, preserving essential input."""
    if "output_capacity_exceeded" in plan.warnings:
        raise ContextCapacityError(
            f"Il piano richiede {plan.required_output_tokens} token di output "
            f"(risposta {plan.response_headroom_tokens}, riserva {plan.reasoning_budget}); "
            f"l'endpoint ne consente {plan.max_completion_tokens}. "
            "Scegli un modello con più output o riduci l'effort; il profilo e gli artefatti restano completi."
        )


_SECTION = re.compile(r"(?m)^\[[A-Z][A-Z _-]*\]")
_PLATFORM_REFERENCE = re.compile(
    re.escape(REFERENCE_START) + r".*?" + re.escape(REFERENCE_END) + r"\n*", re.DOTALL)


def _without_background(system: str, meta: str = "") -> tuple[str, list[str]]:
    """Only optional theory and navigation lists; never sources or map contracts.

    The meta block carries its own bracketed headings: they belong to the
    theory, not to the next top-level section, so the whole block is removed.
    """
    if meta and meta in system:
        start = system.index(meta)
        end = start + len(meta)
        while end < len(system) and system[end] in "\r\n":
            end += 1
        return (system[:start] + system[end:]).strip(), ["optional_theory"]
    matches = list(_SECTION.finditer(system))
    removed = []
    for i in range(len(matches) - 1, -1, -1):
        match = matches[i]
        if match.group() != "[META SYSTEM PROMPT]":
            continue
        end = matches[i + 1].start() if i + 1 < len(matches) else len(system)
        # A heading on the line right after [META SYSTEM PROMPT] is the meta's
        # own title, not a boundary between blocks.
        if i + 1 < len(matches) and not system[match.end():matches[i + 1].start()].strip():
            end = matches[i + 2].start() if i + 2 < len(matches) else len(system)
        system = system[:match.start()] + system[end:]
        removed.append("optional_theory")
    return system.strip(), removed


def _retain_items(text: str, budget: int | None, count: int | None = None) -> str:
    """Keep whole paragraphs/records, never partial instructions or score rows."""
    if budget is None and count is None:
        return text
    items = re.split(r"\n\s*\n", text.strip()) if text.strip() else []
    if count is not None:
        items = items[:count]
    kept = []
    for item in items:
        candidate = "\n\n".join([*kept, item])
        if budget is not None and estimate_tokens(candidate) > budget:
            break
        kept.append(item)
    return "\n\n".join(kept)


def _retain_knowledge(text: str, budget: int | None, count: int | None) -> str:
    """Ranked RAG sources and catalog entries are indivisible records.

    Preserve the catalog frame with every retained entry, without treating its
    heading as a source. Unknown formats remain complete paragraphs.
    """
    if budget is None and count is None:
        return text
    content = text.removeprefix("[KNOWLEDGE]\n")
    sections = re.split(r"(?m)(?=^\[(?:SOURCE \d+|[A-Z][A-Z_ ]*)\])", content)
    records = []
    for section in sections:
        if not section.strip():
            continue
        if re.match(r"\[SOURCE \d+\]", section):
            records.append(section.strip().removesuffix("---").rstrip())
        elif re.search(r"(?m)^- ", section):
            parts = re.split(r"(?m)(?=^- )", section)
            frame = parts.pop(0).strip() if not section.startswith("- ") else ""
            records.extend((frame + "\n" + part).strip() for part in parts)
        else:
            records.extend(p.strip() for p in re.split(r"\n\s*\n", section) if p.strip())
    kept = []
    for record in records:
        if count is not None and len(kept) >= count:
            break
        candidate = "[KNOWLEDGE]\n" + "\n\n".join([*kept, record])
        if budget is not None and estimate_tokens(candidate) > budget:
            break
        kept.append(record)
    return "[KNOWLEDGE]\n" + "\n\n".join(kept) if kept else ""


def token_breakdown(system: str, message: str, history: list, fragments: dict | None = None) -> dict:
    blocks = {}
    remainder = system
    for name, text in (fragments or {}).items():
        if isinstance(text, str) and text and text in remainder:
            blocks[name] = len(text.encode("utf-8")) / 3
            remainder = remainder.replace(text, "", 1)
    # Attribute one system-message overhead, rather than one per conceptual
    # component. Round by differences so block totals match the envelope total.
    allocated = 0
    for name in blocks:
        rounded = round(blocks[name])
        blocks[name] = rounded
        allocated += rounded
    blocks["instructions_and_contracts"] = estimate_tokens(system) - allocated
    blocks["current_message"] = estimate_tokens(message)
    blocks["history"] = sum(estimate_tokens(t["content"]) for t in history)
    return blocks


def fit_context(system: str, message: str, history: list, profile: dict, output_tokens: int | None,
                *, context_data: dict | None = None):
    """Return fitted inputs and a report; fail before dispatch if essentials cannot fit."""
    history = [dict(turn) for turn in history]
    report = {"removed": [], "history_messages_dropped": 0, "estimated": True, **profile}
    report["original_input_tokens"] = estimate_tokens(system) + estimate_tokens(message) + sum(estimate_tokens(t["content"]) for t in history)
    # Metadata belongs to one exact prepared envelope; secondary generation must
    # never inherit the previous counselor turn's substitutions.
    data = context_data if context_data and context_data.get("system") == system else {}
    fragments = dict(data.get("fragments", {}))
    limits = profile.get("limits", {})
    if limits:
        variant = data.get("variants", {}).get(profile.get("level"))
        if limits.get("short_prompt") and variant and data.get("message") == message:
            system, message = variant["system"], variant["message"]
            fragments = dict(variant["fragments"])
            report["prompt_variant"] = profile["level"]
        elif limits.get("short_prompt") and data.get("short") and profile.get("level") not in {"minimo", "totale"}:
            base = data.get("base", "")
            if base and system.count(base) == 1:
                system = system.replace(base, data["short"], 1)
                report["prompt_variant"] = "short"
            else:
                report["prompt_variant"] = "normal_unmatched"
        else:
            report["prompt_variant"] = "normal"
        directive_limit = limits.get("directives_tokens")
        if directive_limit is not None and fragments.get("directives") and estimate_tokens(fragments["directives"]) > directive_limit:
            raise ContextCapacityError("Le direttive obbligatorie superano il tetto del livello: aumenta directives_tokens.")
        for name in ("persona", "profile", "knowledge", "meta"):
            original = fragments.get(name, "")
            if not original or original not in system:
                continue
            replacement = original
            if name == "meta" and not limits.get("meta", True):
                replacement = ""
            elif name != "meta":
                budget = limits.get(f"{name}_tokens")
                count = limits.get("knowledge_top_n") if name == "knowledge" else None
                # Persona is instruction text: retain or omit it as one unit.
                if name == "persona":
                    replacement = "" if budget is not None and estimate_tokens(original) > budget else original
                elif name == "knowledge":
                    replacement = _retain_knowledge(original, budget, count)
                else:
                    replacement = _retain_items(original, budget, count)
            if replacement != original:
                system = system.replace(original, replacement, 1)
                fragments[name] = replacement
                report["removed"].append(name)
        turns = limits.get("history_turns")
        if turns is not None:
            starts = [i for i, turn in enumerate(history) if turn["role"] == "user"]
            start = starts[-turns] if turns and len(starts) > turns else (len(history) if turns == 0 else 0)
            report["history_messages_dropped"] += start
            history = history[start:]
    if profile.get("compact"):
        system, removed = _without_background(system, fragments.get("meta", ""))
        report["removed"].extend(removed)
    window = profile.get("context_tokens")
    budget = profile.get("input_tokens")
    if window:
        available = window - (output_tokens or 1024) - 256
        budget = min(budget, available) if budget else available
    def size():
        return estimate_tokens(system) + estimate_tokens(message) + sum(estimate_tokens(t["content"]) for t in history)
    if budget and size() > budget:
        system, removed = _without_background(system, fragments.get("meta", ""))
        report["removed"].extend(removed)
        if size() > budget:
            # Platform guide excerpts are supporting facts: the configured
            # platform context stays, the excerpt block goes whole.
            system, count = _PLATFORM_REFERENCE.subn("", system)
            if count:
                report["removed"].append("platform_reference")
        # Remove complete old exchanges, retaining chronological native roles.
        while history and size() > budget:
            history.pop(0)
            report["history_messages_dropped"] += 1
            while history and history[0]["role"] != "user":
                history.pop(0)
                report["history_messages_dropped"] += 1
    report["input_tokens"] = size()
    report["output_tokens"] = output_tokens
    report["total_tokens"] = size() + (output_tokens or 1024) + 256
    report["safety_tokens"] = 256
    report["input_budget"] = budget
    report["blocks"] = token_breakdown(system, message, history, fragments)
    if budget is not None and size() > budget:
        raise ContextCapacityError(
            f"Il contesto essenziale richiede circa {size()} token; il modello ne ha {max(0, budget)} disponibili. "
            "Configura un modello con piu contesto o un ripiego adatto."
        )
    return system, message, history, report


def fit_planned_context(system: str, message: str, history: list, profile: dict, plan, config: dict,
                        *, context_data: dict | None = None):
    """Validate the output plan, then fit; return (plan, system, message, history, report).

    On the local channel the reasoning reserve is what yields: capped, reduced
    to the space left after the answer and the fitted input, or switched off.
    The answer headroom and the essential context are never cut for it.
    """
    validate_output_capacity(plan)
    window = profile.get("context_tokens")
    if profile.get("channel") != "locale" or not plan.enabled or not window:
        return (plan, *fit_context(system, message, history, profile, plan.max_tokens, context_data=context_data))
    planned = plan.reasoning_budget or 0
    answer = (plan.max_tokens or 0) - planned
    configured = config.get("local_reasoning_max_tokens")
    cap = min(planned, DEFAULT_LOCAL_REASONING_MAX_TOKENS if configured in (None, "") else int(configured))
    # Old history and background yield to reasoning first; only essentials
    # that cannot fit make the reserve shrink, then switch off.
    for attempt in sorted({cap, min(cap, LOCAL_REASONING_MIN_TOKENS), 0}, reverse=True):
        try:
            fitted = fit_context(system, message, history, profile, answer + attempt, context_data=context_data)
            break
        except ContextCapacityError:
            if attempt == 0:
                raise
    report = fitted[3]
    space = window - report["safety_tokens"] - answer - report["input_tokens"]
    reserve = min(cap, space)
    if reserve == planned:
        return (plan, *fitted)
    status = "reduced" if reserve >= LOCAL_REASONING_MIN_TOKENS else "disabled"
    reserve = reserve if status == "reduced" else 0
    plan = replace(plan, enabled=status == "reduced", reasoning_budget=reserve, max_tokens=answer + reserve,
                   required_output_tokens=answer + reserve,
                   reasoning_control=plan.reasoning_control if reserve else "disabled",
                   warnings=(*plan.warnings, f"local_reasoning_{status}"))
    report.update(output_tokens=plan.max_tokens, total_tokens=report["input_tokens"] + plan.max_tokens + report["safety_tokens"])
    report["local_reasoning"] = {
        "status": status, "warning": f"local_reasoning_{status}", "planned_reserve_tokens": planned,
        "reserve_tokens": reserve, "cap_tokens": cap, "space_tokens": max(0, space),
        "reason": ("Riserva di ragionamento ridotta al tetto locale o allo spazio residuo della finestra."
                   if status == "reduced" else
                   f"Spazio residuo sotto {LOCAL_REASONING_MIN_TOKENS} token: ragionamento spento per questa chiamata."),
    }
    return (plan, *fitted)
