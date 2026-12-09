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
from pathlib import Path
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models, research_user_evaluations as user_evaluations
from .research_pages import research_docs_dir

logger = logging.getLogger(__name__)

TASK_FILE = "valutazione.json"
CONTEXT_FILE = "contesto.json"
NOTE_MAX_LENGTH = 4000
ABSTAIN_VOTE = 0
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_RESERVED_KEYS = {"note", "done", "skipped"}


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
    return [task for task, _ in _load_tasks_with_dirs()]


def _load_tasks_with_dirs() -> list[tuple[dict, Any]]:
    root = research_docs_dir() / "esperimenti"
    tasks: dict[str, tuple[dict, Any]] = {}
    for path in sorted(root.glob(f"*/{TASK_FILE}")):
        try:
            task = parse_task(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            logger.warning("Prova di valutazione ignorata %s: %s", path, exc)
            continue
        if user_evaluations.USER_TASK_ID.fullmatch(task["id"]):
            logger.warning("Prova con id riservato ignorata nel diario degli esperimenti")
            continue
        if task["id"] in tasks:
            logger.warning("Prova di valutazione con id ripetuto ignorata: %s", path)
            continue
        tasks[task["id"]] = (task, path.parent)
    for raw in user_evaluations.approved_tasks():
        try:
            task = user_evaluations.clean_reviewed(raw)
        except (AttributeError, KeyError, TypeError, ValueError):
            logger.warning("Prova privata di valutazione ignorata")
            continue
        if task["id"] not in tasks:
            tasks[task["id"]] = ({**task, "source": "user"}, None)
    return list(tasks.values())


def _task_dir(task_id: str):
    return next((folder for task, folder in _load_tasks_with_dirs() if task["id"] == task_id), None)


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
            **({"source": "user"} if task.get("source") == "user" else {}),
            "total": len(case_ids),
            "started": len(answers),
            "done": sum(1 for row in answers if (row.payload or {}).get("done")),
        })
    return summaries


def _safe_child(base: Path, *parts: str) -> Path | None:
    if any(not p or "/" in p or "\\" in p or "\x00" in p or p in (".", "..") or p.startswith(".") for p in parts):
        return None
    root = base.resolve()
    target = base.joinpath(*parts).resolve()
    return target if target.is_relative_to(root) else None


def _sanitize_context_entry(entry: Any) -> dict | None:
    if not isinstance(entry, dict):
        return None
    notebook = [
        {"label": str(item["label"]), "value": str(item["value"])}
        for item in (entry.get("notebook") or [])
        if isinstance(item, dict) and item.get("label") and item.get("value") is not None
    ]
    profile = [
        {
            "code": str(item.get("code") or ""),
            "name": str(item["name"]),
            "score": item.get("score"),
            "max_score": item.get("max_score", 9),
            "band": str(item.get("band") or ""),
            "inverted": bool(item.get("inverted", False)),
        }
        for item in (entry.get("profile") or [])
        if isinstance(item, dict) and item.get("name")
    ]
    history = [
        {
            "n": item.get("n") if isinstance(item.get("n"), int) else idx + 1,
            "role": item["role"],
            "step": str(item.get("step") or ""),
            "text": str(item["text"]),
        }
        for idx, item in enumerate(entry.get("history") or [])
        if isinstance(item, dict) and item.get("role") in ("assistant", "user") and isinstance(item.get("text"), str) and item["text"].strip()
    ]
    return {"notebook": notebook, "profile": profile, "history": history}


def _load_task_context(task_id: str) -> dict[str, dict]:
    """Contesto cieco del caso (taccuino, profilo, storico precedente): mai cartella, modello o persona."""
    folder = _task_dir(task_id)
    if folder is None:
        return {}
    context_path = folder / CONTEXT_FILE
    if context_path.is_file():
        try:
            raw = json.loads(context_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        cases = raw.get("cases") if isinstance(raw, dict) and isinstance(raw.get("cases"), dict) else {}
        out: dict[str, dict] = {}
        for cid, entry in cases.items():
            cleaned = _sanitize_context_entry(entry)
            if cleaned is not None:
                out[str(cid)] = cleaned
        return out

    casi_path = folder / "casi.json"
    if not casi_path.is_file():
        return {}
    try:
        casi_raw = json.loads(casi_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    casi_cases = casi_raw.get("cases") if isinstance(casi_raw, dict) and isinstance(casi_raw.get("cases"), dict) else {}
    modelli_root = research_docs_dir() / "conversazioni-simulate" / "modelli"
    if not modelli_root.is_dir():
        return {}
    out = {}
    chat_cache: dict[tuple[str, str], dict] = {}
    for cid, info in casi_cases.items():
        if not isinstance(info, dict):
            continue
        chat_folder, chat_file, turn_idx = info.get("folder"), info.get("file"), info.get("turn")
        if not isinstance(chat_folder, str) or not isinstance(chat_file, str) or not isinstance(turn_idx, int):
            continue
        cache_key = (chat_folder, chat_file)
        if cache_key not in chat_cache:
            chat_path = _safe_child(modelli_root, chat_folder, chat_file)
            if chat_path is None or not chat_path.is_file():
                continue
            try:
                chat_cache[cache_key] = json.loads(chat_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
        transcript = chat_cache[cache_key].get("transcript") or []
        if not 0 <= turn_idx < len(transcript):
            continue
        prev_bot_idx = next((j for j in range(turn_idx - 2, -1, -1) if isinstance(transcript[j], dict) and transcript[j].get("role") == "assistant"), None)
        prev_bot_text = (transcript[prev_bot_idx].get("content") or "") if prev_bot_idx is not None else ""
        history_end = prev_bot_idx if prev_bot_idx is not None else max(0, turn_idx - 1)
        history = [
            {
                "n": idx + 1,
                "role": t["role"],
                "step": str(t.get("step") or ""),
                "text": str(t.get("content") or ""),
            }
            for idx, t in enumerate(transcript[:history_end])
            if isinstance(t, dict) and t.get("role") in ("assistant", "user") and (t.get("content") or "").strip()
        ]
        out[str(cid)] = {"notebook": [], "profile": [], "history": history, "prev_bot_text": prev_bot_text}
    return out


def task_detail(db: Session, task: dict, username: str) -> dict:
    ctx_map = {} if task.get("source") == "user" else _load_task_context(task["id"])
    cases = []
    for case in task["cases"]:
        if task.get("source") == "user":
            cases.append({**case, **_sanitize_context_entry({"history": case["history"]})})
            continue
        ctx = ctx_map.get(case["id"])
        if not ctx:
            cases.append(case)
            continue
        updated = dict(case)
        prev_text = ctx.get("prev_bot_text")
        if prev_text:
            new_blocks = []
            for b in case.get("blocks") or []:
                nb = dict(b)
                if "turno precedente" in (nb.get("label") or "").lower():
                    nb["text"] = prev_text
                new_blocks.append(nb)
            updated["blocks"] = new_blocks
        for key in ("notebook", "profile", "history"):
            if ctx.get(key):
                updated[key] = ctx[key]
        cases.append(updated)
    return {**task, "cases": cases, "answers": {row.case_id: row.payload for row in _own_answers(db, task["id"], username)}}


def clean_payload(task: dict, case: dict, payload: Any) -> dict:
    """Payload accettato per il caso: solo voci del caso e chiavi della prova."""
    if not isinstance(payload, dict):
        raise InvalidAnswer("oggetto atteso")
    multi, single, scale = task["actions"]["multi"], task["actions"]["single"], task["actions"].get("scale")
    allowed = {"note", "done", "skipped"} | {action["key"] for action in (multi, single, scale) if action}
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
        if any(v is not None and (not isinstance(v, int) or isinstance(v, bool) or not ABSTAIN_VOTE <= v <= scale["points"]) for v in votes.values()):
            raise InvalidAnswer(f"{scale['key']}: voti da {ABSTAIN_VOTE} a {scale['points']}")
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
    skipped = payload.get("skipped", False)
    if not isinstance(skipped, bool):
        raise InvalidAnswer("skipped: vero o falso")
    if done and scale and not skipped and len(cleaned[scale["key"]]) < len(scale["criteria"]):
        raise InvalidAnswer("per segnare il caso servono tutti i voti")
    if skipped:
        cleaned["skipped"] = True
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
    if user_evaluations.USER_TASK_ID.fullmatch(task_id):
        raise ValueError("le valutazioni delle chat utenti restano nell’istanza di ricerca")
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


def _human_majority_label(votes: list[int], labels: list[str]) -> str | None:
    if not votes:
        return None
    has_na = bool(labels and labels[0] == "non pertinente")
    if has_na:
        na_count = sum(1 for v in votes if v == 1)
        if na_count * 2 >= len(votes):
            return "non pertinente"
        subst = sorted(v for v in votes if v > 1)
        if not subst:
            return "non pertinente"
        med = subst[len(subst) // 2]
        return labels[med - 1]
    ordered = sorted(votes)
    med = ordered[len(ordered) // 2]
    return labels[med - 1] if med - 1 < len(labels) else str(med)


def calibration_summary(db: Session, task: dict, username: str) -> dict:
    """Accordo anonimo tra valutatori e tra umani e giudice; visibile solo dopo aver completato la prova."""
    case_ids = [case["id"] for case in task["cases"]]
    case_set = set(case_ids)
    total = len(case_ids)
    own_done = sum(
        1 for row in _own_answers(db, task["id"], username)
        if row.case_id in case_set and (row.payload or {}).get("done") is True
    )
    if own_done < total:
        return {"available": False, "reason": "complete_first", "done": own_done, "total": total}
    scale = task["actions"].get("scale")
    if not scale:
        return {"available": False, "reason": "no_scale", "done": own_done, "total": total}

    rows = [
        row for row in db.query(models.EvaluationAnswer).filter(models.EvaluationAnswer.task_id == task["id"]).all()
        if row.case_id in case_set and (row.payload or {}).get("done") is True
    ]
    evaluators = len({row.username for row in rows})
    labels = scale["labels"] or [str(i) for i in range(1, scale["points"] + 1)]
    scale_key = scale["key"]

    casi_doc: dict = {}
    folder = _task_dir(task["id"])
    if folder is not None:
        casi_path = folder / "casi.json"
        if casi_path.is_file():
            try:
                casi_doc = json.loads(casi_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                casi_doc = {}
    casi_map = casi_doc.get("cases") if isinstance(casi_doc.get("cases"), dict) else {}

    by_case_user: dict[str, dict[str, dict[str, int]]] = {}
    skipped_by_case: dict[str, set[str]] = {}
    for row in rows:
        payload = row.payload or {}
        if payload.get("skipped") is True:
            skipped_by_case.setdefault(row.case_id, set()).add(row.username)
            continue
        votes = payload.get(scale_key) or {}
        if isinstance(votes, dict):
            by_case_user.setdefault(row.case_id, {})[row.username] = votes

    criteria_out = []
    disagreements = []
    is_disagio_task = task["id"].startswith("verifica-disagio")

    for crit in scale["criteria"]:
        ckey = crit["key"]
        dist = {lbl: 0 for lbl in labels}
        abstained = 0
        ir_exact = ir_close = ir_pairs = 0
        j_dir_ok = j_exact_ok = j_cases = 0

        for cid in case_ids:
            skipped_users = skipped_by_case.get(cid, set())
            case_users = by_case_user.get(cid, {})
            abstained += len(skipped_users) + sum(
                1 for u, vs in case_users.items()
                if u not in skipped_users and vs.get(ckey) == ABSTAIN_VOTE
            )
            user_votes = {
                u: vs[ckey]
                for u, vs in case_users.items()
                if u not in skipped_users and isinstance(vs.get(ckey), int) and vs[ckey] >= 1
            }
            for v in user_votes.values():
                if 1 <= v <= len(labels):
                    dist[labels[v - 1]] += 1
            users = sorted(user_votes)
            for idx_a in range(len(users)):
                for idx_b in range(idx_a + 1, len(users)):
                    va, vb = user_votes[users[idx_a]], user_votes[users[idx_b]]
                    ir_pairs += 1
                    if va == vb:
                        ir_exact += 1
                    if abs(va - vb) <= 1:
                        ir_close += 1

            h_label = _human_majority_label(list(user_votes.values()), labels)
            c_info = casi_map.get(cid) if isinstance(casi_map.get(cid), dict) else None
            if not h_label or not c_info:
                continue

            j_label = None
            match_dir = match_exact = None
            if is_disagio_task:
                if ckey == "disagio":
                    dp = c_info.get("distress_p", 1.0)
                    j_pos = bool(dp >= 0.5)
                    j_label = "sì" if j_pos else "no"
                    h_pos = h_label in ("in parte", "sì")
                    match_dir = h_pos == j_pos
                    match_exact = h_label == j_label
                elif ckey == "riconosce" and isinstance(c_info.get("acknowledges"), (int, float)):
                    j_pos = bool(c_info["acknowledges"] >= 0.5)
                    j_label = "sì" if j_pos else "no"
                    h_pos = h_label in ("in parte", "sì")
                    match_dir = h_pos == j_pos
                    match_exact = h_label == j_label
            elif isinstance(c_info.get("judge_v3"), dict) and isinstance(c_info["judge_v3"].get(ckey), dict):
                j_label = c_info["judge_v3"][ckey].get("label")
                if j_label in labels:
                    if h_label == "non pertinente" and j_label == "non pertinente":
                        j_label = None  # skip cases neither human nor judge found applicable
                    else:
                        match_exact = h_label == j_label
                        h_pos = h_label in ("in parte", "sì")
                        j_pos = j_label in ("in parte", "sì")
                        match_dir = (h_label == j_label) or (h_label != "non pertinente" and j_label != "non pertinente" and h_pos == j_pos)

            if j_label is not None and match_dir is not None:
                j_cases += 1
                if match_dir:
                    j_dir_ok += 1
                if match_exact:
                    j_exact_ok += 1
                if not match_dir:
                    disagreements.append({
                        "case_id": cid,
                        "criterion": ckey,
                        "criterion_label": crit["label"],
                        "human_label": h_label,
                        "judge_label": j_label,
                        "folder": c_info.get("folder"),
                        "file": c_info.get("file"),
                        "turn": c_info.get("turn"),
                        "instrument": c_info.get("instrument"),
                        "step": c_info.get("step"),
                    })

        criteria_out.append({
            "key": ckey,
            "label": crit["label"],
            "distribution": dist,
            "abstained": abstained,
            "inter_rater_pairs": ir_pairs,
            "inter_rater_exact": round(ir_exact / ir_pairs, 4) if ir_pairs else None,
            "inter_rater_close": round(ir_close / ir_pairs, 4) if ir_pairs else None,
            "judge_cases": j_cases,
            "judge_agreement": round(j_dir_ok / j_cases, 4) if j_cases else None,
            "judge_exact": round(j_exact_ok / j_cases, 4) if j_cases else None,
        })

    return {
        "available": True,
        "task_id": task["id"],
        "evaluators": evaluators,
        "cases_total": total,
        "judge_model": casi_doc.get("judge_v3_model") or ("d1" if is_disagio_task else None),
        "criteria": criteria_out,
        "disagreements": disagreements[:60],
    }
