"""Presentation preferences; independent of response length and instrument scoring."""
from __future__ import annotations

from typing import Literal

ResponseFormat = Literal["standard", "bullets", "table"]


def apply_response_format(prompt: str, response_format: str | None, compact: bool = False) -> str:
    instructions = {
        "standard": "Use short conversational paragraphs with restrained emphasis on key words.",
        "bullets": "Use concise Markdown bullet points, bold key ideas, and make priorities and practical actions easy to find.",
        "table": "Use compact Markdown tables for comparisons and summaries, with at most three short columns; the factor profile tables keep their four columns. Keep personal questions and dialogue in brief prose outside the table; do not force a table when there is nothing to compare or summarize.",
    }
    # Il blocco si riconosce dalla sua intestazione: il contratto del turno nomina
    # [VISIBLE RESPONSE FORMAT] in una frase e non deve impedirne l'aggiunta (#750).
    if response_format not in instructions or "[VISIBLE RESPONSE FORMAT]\n" in prompt:
        return prompt
    if compact:
        return (prompt + "\n\n[VISIBLE RESPONSE FORMAT]\n" + instructions[response_format]
                + " Presentation only: keep content, language, length, JSON schemas, private blocks and markers.")
    return prompt + "\n\n[VISIBLE RESPONSE FORMAT]\n" + instructions[response_format] + (
        " This controls presentation only: preserve meaning, sources, required content, language and the response-length budget. "
        "Finish lists and table rows within that budget. Apply only to the student-facing answer, "
        "including a reply field when JSON is required. Preserve all required JSON schemas, private blocks and protocol markers."
    )
