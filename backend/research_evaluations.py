"""Prove di valutazione per docenti e ricercatori (#1140).

Ogni prova è un file `RESEARCH_DOCS_DIR/esperimenti/<esperimento>/valutazione.json`:

    {"id", "title", "description",
     "cases": [{"id", "meta": {chiave: valore},
                "blocks": [{"label", "text", "markdown": bool}],
                "items": ["testo", ...]}],
     "actions": {"multi": {"key": "drop", "label": "Togli"},
                 "single": {"key": "best", "label": "Metti in alto"},
                 "scale": {"key": "voti", "points": 5, "labels": ["pessima", ...],
                           "criteria": [{"key": "ascolto", "label": "Ascolto", "help": "..."}]}},
     "note": true}

`scale` chiede un voto da 1 a `points` per ogni criterio del caso (payload
`{"voti": {"ascolto": 4, ...}}`); una prova con la sola scala può avere casi
senza `items`. Un caso si segna fatto solo con tutti i criteri votati.

I file si rileggono a ogni richiesta: un esperimento nuovo compare senza
riavvio. Un file non valido si salta con un avviso, senza fermare gli altri.
Le risposte stanno in `evaluation_answers`, una per prova, caso e valutatore;
il payload usa le chiavi delle azioni della prova, più `note` e `done`.
"""
import hashlib
import hmac
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models
from .research_pages import research_docs_dir

logger = logging.getLogger(__name__)

TASK_FILE = "valutazione.json"
NOTE_MAX_LENGTH = 4000
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_RESERVED_KEYS = {"note", "done"}


class InvalidTask(ValueError):
    pass


class InvalidAnswer(ValueError):
    pass


def _text(value: Any, field: str, *, required: bool = True) -> str:
    if value is None and not required:
        return ""
    if not isinstance(value, str) or (required and not value.strip()):
        raise InvalidTask(f"{field}: testo atteso")
    return value


def _identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _ID.match(value):
        raise InvalidTask(f"{field}: identificativo non valido")
    return value


def _action(value: Any, field: str) -> dict | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise InvalidTask(f"{field}: oggetto atteso")
    key = _identifier(value.get("key"), f"{field}.key")
    if key in _RESERVED_KEYS:
        raise InvalidTask(f"{field}.key: chiave riservata")
    return {"key": key, "label": _text(value.get("label"), f"{field}.label")}


def _scale(value: Any) -> dict | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise InvalidTask("actions.scale: oggetto atteso")
    key = _identifier(value.get("key"), "actions.scale.key")
    if key in _RESERVED_KEYS:
        raise InvalidTask("actions.scale.key: chiave riservata")
    points = value.get("points")
    if not isinstance(points, int) or isinstance(points, bool) or not 2 <= points <= 10:
        raise InvalidTask("actions.scale.points: intero tra 2 e 10")
    labels = value.get("labels") or []
    if not isinstance(labels, list) or (labels and len(labels) != points) or not all(isinstance(x, str) for x in labels):
        raise InvalidTask("actions.scale.labels: un testo per ogni posizione")
    criteria = value.get("criteria")
    if not isinstance(criteria, list) or not criteria:
        raise InvalidTask("actions.scale.criteria: lista non vuota attesa")
    parsed = [
        {
            "key": _identifier((c or {}).get("key") if isinstance(c, dict) else None, f"actions.scale.criteria[{n}].key"),
            "label": _text(c.get("label"), f"actions.scale.criteria[{n}].label"),
            "help": _text(c.get("help"), f"actions.scale.criteria[{n}].help", required=False),
        }
        for n, c in enumerate(criteria)
    ]
    if len({c["key"] for c in parsed}) != len(parsed):
        raise InvalidTask("actions.scale.criteria: chiavi ripetute")
    return {"key": key, "points": points, "labels": list(labels), "criteria": parsed}


def _case(value: Any, index: int, *, items_required: bool = True) -> dict:
    field = f"cases[{index}]"
    if not isinstance(value, dict):
        raise InvalidTask(f"{field}: oggetto atteso")
    meta = value.get("meta") or {}
    if not isinstance(meta, dict) or any(
        not isinstance(v, (str, int, float, bool)) and v is not None for v in meta.values()
    ):
        raise InvalidTask(f"{field}.meta: oggetto di valori semplici atteso")
    blocks = value.get("blocks") or []
    if not isinstance(blocks, list):
        raise InvalidTask(f"{field}.blocks: lista attesa")
    items = value.get("items") if items_required or value.get("items") is not None else []
    if not isinstance(items, list) or (items_required and not items) or not all(isinstance(i, str) and i.strip() for i in items):
        raise InvalidTask(f"{field}.items: lista di testi attesa")
    if len(set(items)) != len(items):
        raise InvalidTask(f"{field}.items: voci ripetute")
    return {
        "id": _identifier(value.get("id"), f"{field}.id"),
        "meta": {str(k): v for k, v in meta.items()},
        "blocks": [_block(block, f"{field}.blocks[{n}]") for n, block in enumerate(blocks)],
        "items": list(items),
    }


def _block(value: Any, field: str) -> dict:
    if not isinstance(value, dict):
        raise InvalidTask(f"{field}: oggetto atteso")
    return {
        "label": _text(value.get("label"), f"{field}.label", required=False),
        "text": _text(value.get("text"), f"{field}.text", required=False),
        "markdown": bool(value.get("markdown", False)),
    }


def parse_task(data: Any) -> dict:
    """Valida e normalizza il contenuto di un `valutazione.json`."""
    if not isinstance(data, dict):
        raise InvalidTask("oggetto atteso")
    actions = data.get("actions")
    if not isinstance(actions, dict):
        raise InvalidTask("actions: oggetto atteso")
    multi = _action(actions.get("multi"), "actions.multi")
    single = _action(actions.get("single"), "actions.single")
    scale = _scale(actions.get("scale"))
    if not multi and not single and not scale:
        raise InvalidTask("actions: serve almeno un'azione")
    keys = [action["key"] for action in (multi, single, scale) if action]
    if len(set(keys)) != len(keys):
        raise InvalidTask("actions: chiavi uguali")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise InvalidTask("cases: lista non vuota attesa")
    parsed_cases = [_case(case, n, items_required=bool(multi or single)) for n, case in enumerate(cases)]
    if len({case["id"] for case in parsed_cases}) != len(parsed_cases):
        raise InvalidTask("cases: id ripetuti")
    return {
        "id": _identifier(data.get("id"), "id"),
        "title": _text(data.get("title"), "title"),
        "description": _text(data.get("description"), "description", required=False),
        "cases": parsed_cases,
        "actions": {"multi": multi, "single": single, "scale": scale},
        "note": bool(data.get("note", False)),
    }


def load_tasks() -> list[dict]:
    """Prove valide, in ordine di cartella; la prima vince sugli id ripetuti."""
    root = research_docs_dir() / "esperimenti"
    tasks: dict[str, dict] = {}
    for path in sorted(root.glob(f"*/{TASK_FILE}")):
        try:
            task = parse_task(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            logger.warning("Prova di valutazione ignorata %s: %s", path, exc)
            continue
        if task["id"] in tasks:
            logger.warning("Prova di valutazione con id ripetuto ignorata: %s", path)
            continue
        tasks[task["id"]] = task
    return list(tasks.values())


def get_task(task_id: str) -> dict | None:
    return next((task for task in load_tasks() if task["id"] == task_id), None)


def _own_answers(db: Session, task_id: str, username: str) -> list[models.EvaluationAnswer]:
    return (
        db.query(models.EvaluationAnswer)
        .filter(models.EvaluationAnswer.task_id == task_id, models.EvaluationAnswer.username == username)
        .all()
    )


def task_summaries(db: Session, username: str) -> list[dict]:
    summaries = []
    for task in load_tasks():
        case_ids = {case["id"] for case in task["cases"]}
        answers = [row for row in _own_answers(db, task["id"], username) if row.case_id in case_ids]
        summaries.append({
            "id": task["id"],
            "title": task["title"],
            "description": task["description"],
            "total": len(case_ids),
            "started": len(answers),
            "done": sum(1 for row in answers if (row.payload or {}).get("done")),
        })
    return summaries


def task_detail(db: Session, task: dict, username: str) -> dict:
    return {**task, "answers": {row.case_id: row.payload for row in _own_answers(db, task["id"], username)}}


def clean_payload(task: dict, case: dict, payload: Any) -> dict:
    """Payload accettato per il caso: solo voci del caso e chiavi della prova."""
    if not isinstance(payload, dict):
        raise InvalidAnswer("oggetto atteso")
    multi, single, scale = task["actions"]["multi"], task["actions"]["single"], task["actions"].get("scale")
    allowed = {"note", "done"} | {action["key"] for action in (multi, single, scale) if action}
    unknown = set(payload) - allowed
    if unknown:
        raise InvalidAnswer(f"chiavi sconosciute: {', '.join(sorted(unknown))}")
    items = case["items"]
    cleaned: dict = {}
    if multi:
        chosen = payload.get(multi["key"]) or []
        if not isinstance(chosen, list) or any(item not in items for item in chosen):
            raise InvalidAnswer(f"{multi['key']}: voci del caso attese")
        cleaned[multi["key"]] = [item for item in items if item in chosen]
    if single:
        chosen = payload.get(single["key"])
        if chosen is not None and chosen not in items:
            raise InvalidAnswer(f"{single['key']}: voce del caso attesa")
        if multi and chosen is not None and chosen in cleaned[multi["key"]]:
            raise InvalidAnswer("la stessa voce non può avere entrambe le azioni")
        cleaned[single["key"]] = chosen
    if scale:
        votes = payload.get(scale["key"]) or {}
        names = {criterion["key"] for criterion in scale["criteria"]}
        if not isinstance(votes, dict) or set(votes) - names:
            raise InvalidAnswer(f"{scale['key']}: criteri della prova attesi")
        if any(v is not None and (not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= scale["points"]) for v in votes.values()):
            raise InvalidAnswer(f"{scale['key']}: voti da 1 a {scale['points']}")
        cleaned[scale["key"]] = {c["key"]: votes[c["key"]] for c in scale["criteria"] if votes.get(c["key"]) is not None}
    note = payload.get("note")
    if note is not None and not isinstance(note, str):
        raise InvalidAnswer("note: testo atteso")
    note = (note or "").strip()
    if note and not task["note"]:
        raise InvalidAnswer("note: non prevista in questa prova")
    if len(note) > NOTE_MAX_LENGTH:
        raise InvalidAnswer(f"note: al massimo {NOTE_MAX_LENGTH} caratteri")
    cleaned["note"] = note or None
    done = payload.get("done", False)
    if not isinstance(done, bool):
        raise InvalidAnswer("done: vero o falso")
    if done and scale and len(cleaned[scale["key"]]) < len(scale["criteria"]):
        raise InvalidAnswer("per segnare il caso servono tutti i voti")
    cleaned["done"] = done
    return cleaned


def save_answer(db: Session, task_id: str, case_id: str, username: str, payload: dict) -> models.EvaluationAnswer:
    """Crea o aggiorna la risposta del valutatore; tollera due salvataggi in corsa."""
    query = db.query(models.EvaluationAnswer).filter(
        models.EvaluationAnswer.task_id == task_id,
        models.EvaluationAnswer.case_id == case_id,
        models.EvaluationAnswer.username == username,
    )
    row = query.first()
    if row is None:
        try:
            with db.begin_nested():
                row = models.EvaluationAnswer(task_id=task_id, case_id=case_id, username=username, payload=payload)
                db.add(row)
        except IntegrityError:
            row = query.one()
    row.payload = payload
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return row


def evaluator_id(username: str, salt: str) -> str:
    """Identificativo anonimo e stabile: HMAC-SHA256 dello username con il sale."""
    digest = hmac.new(salt.encode("utf-8"), username.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"v-{digest[:16]}"


def _iso(value) -> str | None:
    return value.isoformat() if value else None


def export_answers(db: Session, task_id: str, salt: str) -> dict:
    """Tutte le risposte della prova, senza nomi né email dei valutatori."""
    if not salt:
        raise ValueError("serve un sale non vuoto")
    rows = db.query(models.EvaluationAnswer).filter(models.EvaluationAnswer.task_id == task_id).all()
    answers = sorted(
        (
            {
                "case_id": row.case_id,
                "evaluator": evaluator_id(row.username, salt),
                "payload": row.payload,
                "created_at": _iso(row.created_at),
                "updated_at": _iso(row.updated_at),
            }
            for row in rows
        ),
        key=lambda answer: (answer["case_id"], answer["evaluator"]),
    )
    return {
        "task_id": task_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "evaluators": len({answer["evaluator"] for answer in answers}),
        "answers": answers,
    }
