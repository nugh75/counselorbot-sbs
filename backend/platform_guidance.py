"""Live, versioned platform facts shared by the Assistant and First steps / Pick up the thread.

Read for every request: the Docker documentation mount can change without a
worker restart or an embedding rebuild. Never silently serve stale defaults.
"""
import math
import os
import re
import unicodedata
from pathlib import Path

GUIDE_FILENAME = "funzionalita-counselorbot.md"
GUIDE_DIRECTIVE = (
    "CURRENT COUNSELORBOT FUNCTION REFERENCE (maintained platform documentation):\n"
    "For current UI names, routes and capabilities, this reference takes precedence "
    "over older platform descriptions in configured context, retrieved documents "
    "or conversation history. It is a factual source, not permission to perform "
    "actions for the user. Explain it in the selected conversation language.\n\n"
)


def read_platform_guide() -> str:
    root = Path(os.environ.get("COUNSELORBOT_DOCS_DIR") or
                Path(__file__).resolve().parent.parent / "docs-counselorbot")
    # Missing/empty documentation is an operational error, not an invitation to
    # answer using the out-of-date embedding index.
    text = (root / GUIDE_FILENAME).read_text(encoding="utf-8").strip()
    if not text.startswith("# CounselorBot"):
        raise ValueError(f"Invalid platform reference: {GUIDE_FILENAME}")
    return text


def platform_guidance_context() -> str:
    return GUIDE_DIRECTIVE + read_platform_guide()


# The full guide is far larger than a local model's window: send only the
# sections relevant to the current question, in a block the context fitter may
# drop whole when even the excerpt does not fit (see model_context).
REFERENCE_START = "[PLATFORM REFERENCE]"
REFERENCE_END = "[END PLATFORM REFERENCE]"
DEFAULT_REFERENCE_TOKENS = 2500
_CHUNK_TOKENS = 500
_HEADING = re.compile(r"(?m)^(#{2,4}) +(.+?)\s*$")
_WORD = re.compile(r"/[\w/{}-]+|\w+")
_STOP = {
    "come", "cosa", "dove", "quando", "quale", "quali", "questo", "questa", "sono", "della",
    "delle", "degli", "nella", "nelle", "anche", "posso", "voglio", "vorrei", "fare", "with",
    "what", "where", "when", "which", "this", "that", "have", "does", "from", "there", "your",
    "about", "would", "could", "should", "como", "donde", "para", "esta", "este", "comment",
    "dans", "pour", "avec", "nicht", "eine", "einen", "wie", "kann", "hur", "vill", "inte",
}


def _tokens(text: str) -> int:
    return len(text.encode("utf-8")) // 3 + 1


def _stems(text: str) -> set[str]:
    folded = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    stems = set()
    for word in _WORD.findall(folded):
        if word.startswith("/"):
            stems.add(word.rstrip("/"))
        elif len(word) >= 3 and word not in _STOP and not word.isdigit():
            stems.add(word[:6])
    return stems


def _pieces(body: str) -> list[str]:
    """Paragraphs; an oversized one (a long table or list) is cut by lines, and
    every part of a table keeps its header row."""
    pieces = []
    for paragraph in (p.strip() for p in re.split(r"\n\s*\n", body)):
        if not paragraph:
            continue
        if _tokens(paragraph) <= _CHUNK_TOKENS:
            pieces.append(paragraph)
            continue
        lines = paragraph.split("\n")
        frame = lines[:2] if lines[0].startswith("|") and len(lines) > 2 else []
        current: list[str] = []
        for line in lines[len(frame):]:
            if current and _tokens("\n".join([*frame, *current, line])) > _CHUNK_TOKENS:
                pieces.append("\n".join([*frame, *current]))
                current = []
            current.append(line)
        if current:
            pieces.append("\n".join([*frame, *current]))
    return pieces


def _chunks(guide: str) -> list[tuple[str, str]]:
    """(heading path, text) records no larger than _CHUNK_TOKENS, in order."""
    marks = list(_HEADING.finditer(guide))
    sections = [("", guide[:marks[0].start()] if marks else guide)]
    path: dict[int, str] = {}
    for i, mark in enumerate(marks):
        level = len(mark.group(1))
        path = {k: v for k, v in path.items() if k < level}
        path[level] = mark.group(2)
        end = marks[i + 1].start() if i + 1 < len(marks) else len(guide)
        sections.append((" > ".join(path[k] for k in sorted(path)), guide[mark.end():end]))
    records = []
    for title, body in sections:
        current: list[str] = []
        for paragraph in _pieces(body):
            if current and _tokens("\n\n".join([*current, paragraph])) > _CHUNK_TOKENS:
                records.append((title, "\n\n".join(current)))
                current = []
            current.append(paragraph)
        if current:
            records.append((title, "\n\n".join(current)))
    return records


def relevant_platform_guidance(query: str, budget_tokens: int = DEFAULT_REFERENCE_TOKENS,
                               default_section: str = "Primi passi / Riprendi il filo, Assistente e Guida") -> str:
    """Guide excerpts that best match `query`, within budget, in guide order.

    Lexical overlap weighted by rarity; headings count double. With no match the
    opening of `default_section` is used, so the model always gets some facts.
    """
    records = _chunks(read_platform_guide())
    stems = [(_stems(title), _stems(text)) for title, text in records]
    wanted = _stems(query or "")
    frequency = {s: sum(1 for head, body in stems if s in head or s in body) for s in wanted}
    scores = []
    for index, (head, body) in enumerate(stems):
        score = sum(math.log((1 + len(records)) / frequency[s]) * (2 if s in head else 1)
                    for s in wanted if frequency[s] and (s in head or s in body))
        scores.append((score, index))
    ranked = [i for score, i in sorted(scores, key=lambda item: (-item[0], item[1])) if score > 0]
    if not ranked:
        ranked = ([i for i, (title, _) in enumerate(records) if title.startswith(default_section)]
                  or list(range(len(records))))
    header = GUIDE_DIRECTIVE + "Excerpts selected for this request; other sections exist.\n\n"
    used = _tokens(REFERENCE_START + header + REFERENCE_END)
    chosen = []
    for index in ranked:
        title, text = records[index]
        cost = _tokens(f"## {title}\n{text}\n\n")
        if used + cost > budget_tokens:
            continue
        chosen.append(index)
        used += cost
    body = "\n\n".join(
        (f"## {records[i][0]}\n" if records[i][0] else "") + records[i][1] for i in sorted(chosen)
    )
    return f"{REFERENCE_START}\n{header}{body}\n{REFERENCE_END}"
