#!/usr/bin/env python3
"""One question per stage, at its opening: align the stored prompts (#1201).

The plan is a table of approved before -> after sentences. Default is a dry
run that prints, for each key, whether it is already new, needs changing or is
missing (neither the old nor the new sentence is there). With --apply the whole
table is written in one transaction; a single MANCANTE aborts before writing.

Run it inside the backend container, against the database it should change:

    docker exec -i -w /app <container> python scripts/single_question_prompts.py
    docker exec -i -w /app <container> python scripts/single_question_prompts.py --apply

Never run it on a real database from this repository: the Timoniere applies it
after testing on a disposable Postgres.
"""
from __future__ import annotations

import argparse
import dataclasses
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import models, prompt_revisions  # noqa: E402

NOTE = "#1201 una domanda per tappa, all'apertura"
AUTHOR = "single_question_prompts"

ALREADY_NEW = "già nuovo"
TO_CHANGE = "da cambiare"
MISSING = "MANCANTE"

SCOPE_CONFIG = prompt_revisions.SCOPE_CONFIG
SCOPE_STEP = prompt_revisions.SCOPE_GUIDED_STEP


@dataclasses.dataclass(frozen=True)
class Replacement:
    """One approved substitution. `befores` covers variants of the same phrase."""

    scope: str
    key: str
    befores: tuple[str, ...]
    after: str
    label: str = ""


@dataclasses.dataclass
class KeyResult:
    scope: str
    key: str
    status: str
    missing: list[str] = dataclasses.field(default_factory=list)
    changes: int = 0


ANCHOR_OLD = (
    "[ANCHOR] Close with ONE short question that ties the reading to the student's own experience, "
    "drawn from what this student has actually said and from the factors just read - not from a fixed "
    "set of openers. Vary it between steps and never reuse a closing formula the conversation already "
    "carries. One question, at the very end, and nothing after it. This step explains and asks; it does "
    "not advise."
)
ANCHOR_NEW = (
    "[ANCHOR] Close by tying the reading, in one or two sentences, to what this student has actually "
    "said, without a question - not with a fixed formula, and never reusing a closing the conversation "
    "already carries. Nothing after it. This step explains; it does not ask and does not advise."
)

STAY_OLD = "Stay with this area: exactly ONE question per turn on what they do, how they choose and what it produces."
STAY_OLD_LONG = (
    "Stay with this area: exactly ONE question per turn on what they do, how they choose and what it "
    "produces; explore other aspects in later turns only if needed."
)
STAY_NEW = (
    "Stay with this area: after the opening question ask no further questions; give back what they do, "
    "how they choose and what it produces, in their words."
)


SUBSTITUTIONS: tuple[Replacement, ...] = (
    # --- A. configs ---------------------------------------------------------
    Replacement(SCOPE_CONFIG, "prompt_factor", (ANCHOR_OLD,), ANCHOR_NEW, "ancora fattori QSA"),
    Replacement(SCOPE_CONFIG, "prompt_qpcc_factor", (ANCHOR_OLD,), ANCHOR_NEW, "ancora fattori QPCC"),
    Replacement(
        SCOPE_CONFIG,
        "prompt_savickas_interview",
        ("Conduct a structured narrative interview, one question at a time.",),
        "Conduct a structured narrative interview: one main question per step, asked at its opening.",
        "Savickas: una domanda principale per tappa",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_savickas_interview",
        (
            "When you receive short answers, ask ONE concrete follow-up, then wait for the next answer. "
            "For each step ask few questions: one main question and at most two follow-ups.",
        ),
        "After the main question ask no follow-up questions: give back what the person said in their own "
        "words; if the answer is short, say they can add an example if they wish.",
        "Savickas: niente follow-up",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_savickas_interview",
        ("When the step is complete (or you reach the limit),",),
        "When the step is complete (or after about five exchanges),",
        "Savickas: limite in scambi",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_savickas_interview",
        ("Periodically restate briefly what has emerged to check understanding.",),
        "Periodically restate briefly what has emerged.",
        "Savickas: restituzione senza verifica",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_qpcc_interview",
        (
            "For each step ask ONE open main question tied to the area, listen, and add at most two concrete "
            "follow-up micro-questions. When you receive short answers, invite a real example. When the area "
            "is covered (or you reach the follow-up limit) ",
        ),
        "For each step ask ONE open main question tied to the area, at its opening, then listen: ask no "
        "follow-up questions. When you receive short answers, say they can add a real example if they wish. "
        "When the area is covered (or after about five exchanges) ",
        "QPCC: niente follow-up",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_futuro_interview",
        (
            "Ask exactly ONE open question per turn on a single aspect, never a list of questions, using the "
            "person's own words; explore other aspects in later turns only if needed.",
        ),
        "Ask exactly ONE open question per step, at its opening, on a single aspect, using the person's own "
        "words; in later turns ask no further questions: give back what they said and, if useful, name one "
        "aspect they could add.",
        "Futuro: una domanda per tappa",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_savickas_summary",
        (" End with a reflection question useful for the next step. On the last line",),
        " On the last line",
        "Savickas: sintesi senza domanda",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_qpcc_summary",
        (" End with a reflection question useful for the next step. On the last line",),
        " On the last line",
        "QPCC: sintesi senza domanda",
    ),
    Replacement(
        SCOPE_CONFIG,
        "prompt_futuro_summary",
        (" End with a reflective question about what they take away. On the last line",),
        " On the last line",
        "Futuro: sintesi senza domanda",
    ),
    # --- B. guided_steps ----------------------------------------------------
    *(
        Replacement(
            SCOPE_STEP,
            step,
            ("Wait for the answer before asking one useful follow-up in a later turn.",),
            "Ask no follow-up question: when they answer, give back what emerged in their words.",
            "Savickas: niente follow-up",
        )
        for step in ("savickas-q1", "savickas-q2", "savickas-q3", "savickas-q4", "savickas-q5")
    ),
    Replacement(SCOPE_STEP, "qpcc-comunicazione", (STAY_OLD_LONG, STAY_OLD), STAY_NEW, "QPCC: niente follow-up"),
    Replacement(SCOPE_STEP, "qpcc-controllo", (STAY_OLD_LONG, STAY_OLD), STAY_NEW, "QPCC: niente follow-up"),
    Replacement(
        SCOPE_STEP,
        "qpcc-controllo",
        ("touch the other scale in a later turn only if needed",),
        "name the other scale in a later turn only if useful, without a question",
        "QPCC: altra scala nominata",
    ),
    Replacement(SCOPE_STEP, "qpcc-volizione", (STAY_OLD_LONG, STAY_OLD), STAY_NEW, "QPCC: niente follow-up"),
    Replacement(
        SCOPE_STEP,
        "qpcc-volizione",
        ("Explore the other aspect in a later turn only if needed.",),
        "Name the other aspect in a later turn only if useful, without a question.",
        "QPCC: altro aspetto nominato",
    ),
    Replacement(SCOPE_STEP, "qpcc-elaborazione", (STAY_OLD_LONG, STAY_OLD), STAY_NEW, "QPCC: niente follow-up"),
    Replacement(
        SCOPE_STEP,
        "qpcc-elaborazione",
        ("Explore the other aspect in a later turn only if needed.",),
        "Name the other aspect in a later turn only if useful, without a question.",
        "QPCC: altro aspetto nominato",
    ),
    Replacement(SCOPE_STEP, "qpcc-convinzioni", (STAY_OLD_LONG, STAY_OLD), STAY_NEW, "QPCC: niente follow-up"),
    Replacement(
        SCOPE_STEP,
        "qpcc-convinzioni",
        ("Explore other aspects in later turns only if needed.",),
        "Name other aspects in later turns only if useful, without a question.",
        "QPCC: altri aspetti nominati",
    ),
    Replacement(
        SCOPE_STEP,
        "qpcc-sintesi",
        ("End with one reflection question and [[AVANZA_STEP]] on the last line.",),
        "Put only [[AVANZA_STEP]] on the last line.",
        "QPCC: sintesi senza domanda",
    ),
    Replacement(
        SCOPE_STEP,
        "futuro-accende",
        (
            "In later turns explore, one aspect at a time, what they learn informally in those moments, "
            "what they would do even without a reward, and what makes them want to continue.",
        ),
        "In later turns, without new questions, give back one aspect at a time: what they learn informally "
        "in those moments, what they would do even without a reward, and what makes them want to continue.",
        "Futuro: restituzione senza domande",
    ),
    Replacement(
        SCOPE_STEP,
        "futuro-accende",
        ("if an example comes, ask what exactly they do in it.",),
        "if an example comes, give back what exactly they do in it.",
        "Futuro: esempio restituito",
    ),
    Replacement(
        SCOPE_STEP,
        "futuro-riconosco",
        (
            "compare their choice with the data in a descriptive, tentative way and ask what they recognise "
            "or what does not fit",
        ),
        "compare their choice with the data in a descriptive, tentative way, saying what seems to fit and "
        "what does not",
        "Futuro: confronto descrittivo",
    ),
    Replacement(
        SCOPE_STEP,
        "futuro-passo",
        (
            "In later turns help them make it concrete but small: what exactly, when, with whom, and how "
            "they will notice it happened.",
        ),
        "In later turns, without new questions, help them make it concrete but small by giving back what "
        "exactly, when, with whom and how they will notice it happened, as far as they said it.",
        "Futuro: passo restituito",
    ),
    Replacement(
        SCOPE_STEP,
        "futuro-passo",
        (" Close by asking what they take away from the path. On the last line",),
        " On the last line",
        "Futuro: sintesi senza domanda",
    ),
)


def _rows(db) -> tuple[dict[str, str], dict[str, str]]:
    configs = {row.key: (row.value or "") for row in db.query(models.Config).all()}
    steps = {row.id: (row.prompt or "") for row in db.query(models.GuidedStep).all()}
    return configs, steps


def _current(scope: str, key: str, configs: dict[str, str], steps: dict[str, str]) -> str | None:
    return configs.get(key) if scope == SCOPE_CONFIG else steps.get(key)


def _status(replacement: Replacement, value: str | None) -> tuple[str, str | None]:
    if value is None:
        return MISSING, replacement.befores[0]
    for before in replacement.befores:
        if before in value:
            return TO_CHANGE, before
    if replacement.after and replacement.after in value:
        return ALREADY_NEW, None
    return MISSING, replacement.befores[0]


def plan(db) -> list[KeyResult]:
    """Dry-run status for every key, in table order."""
    configs, steps = _rows(db)
    values = {SCOPE_CONFIG: configs, SCOPE_STEP: steps}
    grouped: dict[tuple[str, str], KeyResult] = {}
    for replacement in SUBSTITUTIONS:
        value = _current(replacement.scope, replacement.key, configs, steps)
        # Show the state of the live text, not the working copy: every phrase
        # of the same key is evaluated against what the database holds now.
        status, missing = _status(replacement, value)
        result = grouped.setdefault(
            (replacement.scope, replacement.key),
            KeyResult(replacement.scope, replacement.key, ALREADY_NEW),
        )
        if status == MISSING:
            result.status = MISSING
            if missing:
                result.missing.append(f"{replacement.label}: {missing}")
        elif status == TO_CHANGE and result.status != MISSING:
            result.status = TO_CHANGE
            result.changes += 1
    return list(grouped.values())


def _replace(replacement: Replacement, value: str) -> str:
    for before in replacement.befores:
        if before in value:
            return value.replace(before, replacement.after)
    return value


def apply(db) -> tuple[list[KeyResult], int]:
    """Validate the whole table, then write it in one transaction.

    Raises RuntimeError without writing when any phrase is MANCANTE.
    """
    results = plan(db)
    missing = [result for result in results if result.status == MISSING]
    if missing:
        details = "; ".join(
            f"{result.scope}:{result.key} -> {', '.join(result.missing)}" for result in missing
        )
        raise RuntimeError(f"Frasi mancanti, nessuna scrittura: {details}")

    configs, steps = _rows(db)
    values = {SCOPE_CONFIG: configs, SCOPE_STEP: steps}
    written = 0
    for replacement in SUBSTITUTIONS:
        scope_values = values[replacement.scope]
        if replacement.key not in scope_values:
            continue
        current = scope_values[replacement.key]
        updated = _replace(replacement, current)
        if updated == current:
            continue
        prompt_revisions.ensure_baseline(db, replacement.scope, replacement.key, current)
        if not prompt_revisions.write_live(db, replacement.scope, replacement.key, updated):
            raise RuntimeError(f"Riga sparita durante l'applicazione: {replacement.scope}:{replacement.key}")
        prompt_revisions.record(
            db,
            replacement.scope,
            replacement.key,
            updated,
            prompt_revisions.ORIGIN_ADMIN,
            author=AUTHOR,
            note=NOTE,
        )
        scope_values[replacement.key] = updated
        written += 1
    return results, written


def _print(results: Iterable[KeyResult], *, applied: int | None = None) -> None:
    for result in results:
        status = result.status
        extra = ""
        if status == TO_CHANGE:
            extra = f" ({result.changes} frasi)"
        elif status == MISSING:
            extra = " - " + "; ".join(result.missing)
        print(f"{result.scope}:{result.key:<32} {status}{extra}")
    if applied is None:
        print("\nDry-run: nessuna scrittura. Usa --apply per applicare.")
    else:
        print(f"\nApplicate {applied} sostituzioni in una transazione.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="scrivi le sostituzioni in una transazione")
    args = parser.parse_args(argv)

    from backend.database import SessionLocal

    db = SessionLocal()
    try:
        if not args.apply:
            results = plan(db)
            _print(results)
            return 1 if any(result.status == MISSING for result in results) else 0
        results, written = apply(db)
        db.commit()
        _print(results, applied=written)
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
