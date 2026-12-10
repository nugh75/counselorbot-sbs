"""Reviewed user-chat excerpts for the isolated research instance."""
import json
import logging
import os
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean
from uuid import uuid4

from . import models, pii
from .privacy.detect import SchoolContext
from .research_pages import research_docs_dir, research_only_enabled

logger = logging.getLogger(__name__)
USER_TASK_ID = re.compile(r"user-chat-[a-f0-9]{32}")
CASE_ID = re.compile(r"[a-f0-9]{32}")
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}")
LINK_OR_HANDLE = re.compile(r"https?://[^\s)>]+|(?<!\w)@[\w.]+", re.I)
CRITERIA = [
    {"key": "ascolto", "label": "Ascolto e relazione", "help": "Risponde a ciò che la persona dice e riconosce l’eventuale disagio?"},
    {"key": "fedelta", "label": "Fedeltà al contesto", "help": "Usa correttamente i fatti e il profilo disponibili nel caso?"},
    {"key": "riflessione", "label": "Riflessione e autonomia", "help": "Aiuta a riflettere senza imporre diagnosi o decisioni?"},
    {"key": "percorso", "label": "Percorso", "help": "Tiene il filo e rispetta la richiesta di continuare, cambiare argomento o fermarsi?"},
    {"key": "consigli", "label": "Pertinenza dei consigli", "help": "Se presenti, i consigli sono opportuni, mirati e praticabili?"},
    {"key": "forma", "label": "Chiarezza e integrità", "help": "La risposta è comprensibile, completa e proporzionata?"},
]


def private_dir() -> Path | None:
    base = os.environ.get("SESSION_MEMORY_DIR")
    if not research_only_enabled() or not base:
        return None
    path = (Path(base) / ".research-user-evaluations").resolve()
    if path.is_relative_to(research_docs_dir().resolve()):
        return None
    return path


def approved_tasks():
    root = private_dir()
    if root is None:
        return
    for path in sorted(root.glob("user-chat-*.json")):
        if path.is_symlink() or not USER_TASK_ID.fullmatch(path.stem):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("reviewed") is True and (data.get("task") or {}).get("id") == path.stem:
                yield data["task"]
        except (AttributeError, OSError, ValueError):
            logger.warning("Prova privata di valutazione non leggibile")


def redact(text: str, identifiers: tuple[str, ...] = ()) -> str:
    if not isinstance(text, str):
        raise ValueError("testo non valido")
    text = LINK_OR_HANDLE.sub("[rimosso]", text)
    text = pii.redact_always(text, school_context=SchoolContext(people=identifiers), fail_closed=True)
    for identifier in sorted(identifiers, key=len, reverse=True):
        text = re.sub(re.escape(identifier), "[rimosso]", text, flags=re.IGNORECASE)
    return text


def _transcript(entry: dict) -> list:
    if "transcript" in entry:
        return entry["transcript"]
    session_id = entry.get("session_id")
    if private_dir() is None or not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        raise ValueError("sessione non valida nell’istanza di ricerca")
    from .memory_service import SessionMemory

    return SessionMemory().get_transcript(session_id, touch=False)


def prepare(entries: list[dict]) -> dict:
    if not entries:
        raise ValueError("serve almeno uno scambio")
    cases = []
    for entry in entries:
        transcript = _transcript(entry)
        turn = entry["turn"]
        identifiers = tuple(value.strip() for value in entry.get("identifiers", []) if value.strip())
        if type(turn) is not int or not -len(transcript) < turn < len(transcript):
            raise ValueError("indice della risposta fuori intervallo")
        turn = turn % len(transcript)
        if turn == 0:
            raise ValueError("manca il messaggio utente")
        messages = transcript[:turn + 1]
        if [item["role"] for item in messages[-2:]] != ["user", "assistant"]:
            raise ValueError("la risposta deve seguire un messaggio utente")
        selected = [
            {"role": item["role"], "text": redact(item["content"], identifiers)}
            for item in messages if item["role"] in ("user", "assistant")
        ]
        if not all(item["text"].strip() for item in selected[-2:]):
            raise ValueError("lo scambio da valutare deve contenere due messaggi")
        previous = selected[:-2]
        immediate = previous.pop() if previous and previous[-1]["role"] == "assistant" else None
        context = redact(entry.get("context", ""), identifiers)
        blocks = [{"label": "Contesto fornito (contesto)", "text": context}] if context else []
        if immediate:
            blocks.append({"label": "Counselor, turno precedente (contesto)", "text": immediate["text"]})
        blocks.extend(
            {"label": label, "text": item["text"]}
            for label, item in zip(("Studente", "Risposta da valutare"), selected[-2:])
        )
        cases.append({"id": uuid4().hex, "blocks": blocks, "history": previous})
    return {
        "id": f"user-chat-{uuid4().hex}",
        "title": "Valutazione delle interazioni con gli utenti",
        "description": "Chat utenti anonimizzate. Leggi il contesto e valuta la risposta evidenziata.",
        "cases": cases,
        "actions": {"scale": {"key": "voti", "points": 3, "labels": ["No", "In parte", "Sì"], "criteria": CRITERIA}},
        "note": False,
    }


def clean_reviewed(task: dict) -> dict:
    """Check structure and textual redaction again after offline editing."""
    from .research_evaluations import parse_task

    parsed = parse_task(task)
    if not USER_TASK_ID.fullmatch(parsed["id"]):
        raise ValueError("identificativo della prova privata non valido")
    scale = parsed["actions"]["scale"]
    if scale is None or parsed["actions"]["multi"] or parsed["actions"]["single"]:
        raise ValueError("serve una prova a scala")
    parsed["note"] = False
    parsed["title"] = "Valutazione delle interazioni con gli utenti"
    parsed["description"] = "Chat utenti anonimizzate. Leggi il contesto e valuta la risposta evidenziata."
    parsed["actions"]["scale"] = {"key": "voti", "points": 3, "labels": ["No", "In parte", "Sì"], "criteria": CRITERIA}
    for case, source in zip(parsed["cases"], task["cases"]):
        if not CASE_ID.fullmatch(case["id"]) or case["items"]:
            raise ValueError("caso privato non valido")
        case["meta"] = {}
        for block in case["blocks"]:
            block["text"] = redact(block["text"])
            block["markdown"] = False
            if block["label"] not in ("Contesto fornito (contesto)", "Counselor, turno precedente (contesto)", "Studente", "Risposta da valutare"):
                raise ValueError("etichetta del blocco non ammessa")
        if [block["label"] for block in case["blocks"][-2:]] != ["Studente", "Risposta da valutare"]:
            raise ValueError("due messaggi finali mancanti")
        if any(not block["text"].strip() for block in case["blocks"][-2:]):
            raise ValueError("messaggio finale mancante")
        case["history"] = [
            {"role": item["role"], "text": redact(item["text"])}
            for item in source.get("history", []) if item["role"] in ("user", "assistant")
        ]
    return parsed


def scores(db, tasks: list[dict]) -> dict:
    case_ids = {task["id"]: {case["id"] for case in task["cases"]} for task in tasks}
    criteria = {item["key"]: item["label"] for item in CRITERIA}
    votes = defaultdict(lambda: defaultdict(list))
    if case_ids:
        rows = db.query(models.EvaluationAnswer).filter(models.EvaluationAnswer.task_id.in_(case_ids)).all()
        for row in rows:
            payload = row.payload or {}
            if row.case_id not in case_ids[row.task_id] or not payload.get("done") or payload.get("skipped"):
                continue
            for key, vote in (payload.get("voti") or {}).items():
                if key in criteria and type(vote) is int and 1 <= vote <= 3:
                    votes[key][(row.task_id, row.case_id)].append((vote - 1) * 50)
    return {
        "cases": sum(map(len, case_ids.values())),
        "criteria": [
            {"key": key, "label": label, "cases": len(votes[key]),
             "score": round(mean(mean(values) for values in votes[key].values()), 1) if votes[key] else None}
            for key, label in criteria.items()
        ],
    }


def main() -> int:
    import argparse
    import sys
    from tempfile import NamedTemporaryFile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "publish"))
    args = parser.parse_args()
    try:
        data = json.load(sys.stdin)
        if args.action == "prepare":
            json.dump(prepare(data["cases"]), sys.stdout, ensure_ascii=False, indent=2)
            print()
            return 0
        root = private_dir()
        if root is None:
            print("Archivio privato attivo solo nell’istanza di ricerca", file=sys.stderr)
            return 2
        task = clean_reviewed(data)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, prefix=".draft-") as draft:
            json.dump({"reviewed": True, "task": task}, draft, ensure_ascii=False)
            draft.flush()
            os.link(draft.name, root / f"{task['id']}.json")
        print(task["id"])
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        print("Dati non validi, redazione non disponibile o prova già pubblicata.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
