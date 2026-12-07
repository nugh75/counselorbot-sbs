"""Contract for the official six-factor QPCS profile."""

import json
import re
from pathlib import Path

FACTORS = json.loads(Path(__file__).with_name("qpcs_schema.json").read_text(encoding="utf-8"))
CODES = tuple(factor["code"] for factor in FACTORS)
STEP_CODES = {
    "qpcs-comunicazione": ("F1",),
    "qpcs-emozioni": ("F2",),
    "qpcs-volizione": ("F3",),
    "qpcs-apprendimento": ("F4",),
    "qpcs-prospettiva": ("F5",),
    "qpcs-fiducia": ("F6",),
}
SCORING_UNAVAILABLE = "Import the six QPCS stanines from Competenze Strategiche."
LEGACY_DETAIL = "qpcs_legacy_profile"


def names(language="it"):
    return {f["code"]: f["labels"].get(language or "it", f["labels"]["it"]) for f in FACTORS}


def validate_scores(scores):
    if not isinstance(scores, dict) or set(scores) != set(CODES):
        raise ValueError("QPCS requires all six official factors F1–F6. Historical S1–S5 scores cannot be reused.")
    if any(type(value) not in (int, float) or not 1 <= value <= 9 or int(value) != value
           for value in scores.values()):
        raise ValueError("QPCS scores must be integer stanines from 1 to 9")
    return scores


def score_context(text, language="it"):
    if not text:
        return ""
    if re.search(r"\bS[1-5]\b", text, re.IGNORECASE):
        raise ValueError("Historical QPCS score context")
    matches = re.findall(
        r"^[ \t]*(?:-[ \t]*)?(F[1-6])(?:[ \t]*\([^\r\n]*\))?[ \t]*[:=]"
        r"[ \t]*([1-9])(?:\.0+)?[ \t]*/[ \t]*9[ \t]*\r?$",
        text, re.IGNORECASE | re.MULTILINE,
    )
    if len(matches) != len(CODES):
        raise ValueError("QPCS score context requires six stanines")
    scores = validate_scores({code.upper(): int(value) for code, value in matches})
    labels = names(language)
    return "\n".join(f"- {code} ({labels[code]}): {scores[code]}/9" for code in CODES)


def directive(phase=None):
    labels = names("en")
    scales = "; ".join(f"{code} {labels[code]}" for code in CODES)
    scope = STEP_CODES.get(phase, CODES)
    return (
        "[CANONICAL QPCS PROFILE]\n"
        "The official QPCS has 55 items and six direct stanine scales from 1 to 9: "
        f"{scales}. The profile contains the person's self-perceptions about learning and work. "
        "Check each reading with a concrete example and accept corrections. "
        "A high F2 is a perceived resource for managing anxiety. "
        "F5 concerns meaning and direction and F6 concerns perceived competence. "
        "Use F1–F6 and their supplied scores only. Disregard conflicting obsolete S1–S5 instructions or history. "
        f"Current step factors: {', '.join(scope)}."
    )
