"""API studente per Primi passi / Riprendi il filo."""
from __future__ import annotations

import json as _json
import logging
import uuid
from datetime import UTC, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session

from .. import auth, models, personal_api
from ..chat_logic import ThinkStreamSplitter
from ..chat_preferences import ResponseFormat
from ..class_access import is_staff, require_tool, resolve_access
from ..database import get_personal_ai_db as get_db
from ..orientation import (
    ReplyStreamExtractor,
    analyze_turn,
    normalize_language,
    parse_analysis,
    prepare_turn,
)
from ..practice_notebooks import requested_practice_notebook
from ..resume import build_resume
from ..sse import heartbeat
from ..strategy_memory import shared_response_memory
from ..student_context import latest_learner_profile

router = APIRouter()
logger = logging.getLogger(__name__)


def _resume_overview(db, owner: str, practice):
    """Resume cards for the UI and the prompt. Forum stays in the UI only:
    ``prepare_turn``/``analyze_turn`` drop forum cards from the AI prompt.
    Teacher training (practice) never reads the real student's resume."""
    if practice is not None:
        return {"started": False, "items": []}
    return build_resume(db, owner)

MAX_MESSAGES = 40
MAX_MESSAGE_CHARS = 4000

WELCOME = {
    "it": "Sono {name}: ti consiglio uno strumento da cui partire, in base a ciò che vuoi affrontare. Non serve farli tutti: lavoriamo una domanda alla volta, in più turni e, se serve, in più incontri. Per un primo dialogo puoi riservare circa 20–40 minuti: è un tempo da organizzare secondo le tue esigenze, non una durata fissa; possiamo anche affrontare un solo tema e continuare più avanti. In alto trovi la Guida e l’Assistente; nell’Area studente restano taccuino, libretti e sessioni. Cosa vuoi affrontare oggi?",
    "en": "I am {name}: I suggest one tool to start with, based on what you want to address. You do not need to do them all: we work one question at a time, over several turns and, if needed, several visits. You can set aside about 20–40 minutes for a first conversation: this is a flexible planning window, not a fixed duration; we can also address just one topic and continue later. The Guide and Assistant are at the top; your Student area keeps your notebook, booklets and sessions. What would you like to address today?",
    "es": "Soy {name}: te recomiendo una herramienta para empezar según lo que quieras abordar. No hace falta hacerlas todas: trabajamos una pregunta a la vez, en varios turnos y, si hace falta, varios encuentros. Puedes reservar unos 20–40 minutos para un primer diálogo: es una orientación para organizarte, no una duración fija; también podemos abordar un solo tema y continuar más adelante. Arriba están la Guía y el Asistente; el Área del estudiante guarda tu cuaderno, cuadernillos y sesiones. ¿Qué quieres abordar hoy?",
    "fr": "Je suis {name} : je vous conseille un outil pour commencer selon votre besoin. Il n’est pas nécessaire de tous les faire : avançons une question à la fois, sur plusieurs tours et, si nécessaire, plusieurs rencontres. Vous pouvez réserver environ 20–40 minutes pour un premier dialogue : c’est un repère pour vous organiser, pas une durée fixe ; nous pouvons aussi aborder un seul sujet et continuer plus tard. Le Guide et l’Assistant sont en haut ; l’Espace élève conserve votre carnet, vos livrets et vos sessions. Que souhaitez-vous aborder aujourd’hui ?",
    "de": "Ich bin {name}: Ich empfehle dir ein Werkzeug für den Einstieg, passend zu deinem Anliegen. Du musst nicht alle nutzen: Wir arbeiten mit einer Frage nach der anderen, in mehreren Dialogschritten und bei Bedarf mehreren Treffen. Für ein erstes Gespräch kannst du etwa 20–40 Minuten einplanen: Das ist ein flexibler Zeitrahmen, keine feste Dauer; wir können auch nur ein Thema angehen und später fortfahren. Oben findest du Anleitung und Assistent; im Bereich für Lernende bleiben Notizbuch, Arbeitshefte und Sitzungen. Was möchtest du heute angehen?",
    "sv": "Jag är {name}: jag föreslår ett verktyg att börja med utifrån det du vill arbeta med. Du behöver inte göra alla: vi tar en fråga i taget, över flera turer och vid behov flera tillfällen. Du kan avsätta ungefär 20–40 minuter för ett första samtal: det är en flexibel planeringsram, ingen fast tidsåtgång; vi kan också ta bara ett ämne och fortsätta senare. Guiden och Assistenten finns högst upp; Elevområde sparar din anteckningsbok, dina arbetshäften och dina sessioner. Vad vill du arbeta med idag?"
}

TOOL_NAMES = {
    "it": {"first": "Primi passi", "resume": "Riprendi il filo"},
    "en": {"first": "First steps", "resume": "Pick up the thread"},
    "es": {"first": "Primeros pasos", "resume": "Retoma el hilo"},
    "fr": {"first": "Premiers pas", "resume": "Reprends le fil"},
    "de": {"first": "Erste Schritte", "resume": "Den Faden wieder aufnehmen"},
    "sv": {"first": "Första stegen", "resume": "Ta upp tråden"},
}


class StartRequest(BaseModel):
    language: str = "it"
    new_session: bool = False
    counselor_id: int | None = None
    # Taccuino di prova del docente: vale solo con "practice", per un docente
    # proprietario del taccuino (riverificato dal server a ogni richiesta).
    notebook_context: Literal["practice"] | None = None
    practice_notebook_id: int | None = None


class MessageRequest(BaseModel):
    response_format: ResponseFormat = "standard"
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    language: str = "it"
    notebook_context: Literal["practice"] | None = None
    practice_notebook_id: int | None = None
    # Accepted for continuation parity with the streaming chats. The stream
    # re-asks the turn and replaces the visible text, never duplicates it.
    partial_response: str = Field(default="", max_length=MAX_MESSAGE_CHARS * 2)

    @validator("message", pre=True)
    def _trim_message(cls, value):
        text = str(value or "").strip()
        if not text:
            raise ValueError("message is required")
        return text[:MAX_MESSAGE_CHARS]


def _owner(current_user: dict) -> str:
    return str(current_user.get("username") or "").strip()


def _recommendable_tools(db: Session, identity: dict) -> set[str]:
    allowed = set(resolve_access(db, identity)["tool_keys"])
    if is_staff(identity):
        # Staff may also use active teacher instruments; class restrictions never apply.
        allowed.update(code for (code,) in db.query(models.Instrument.code).filter(
            models.Instrument.is_active.is_(True), models.Instrument.target_audience == "teacher"))
    return allowed


def _serialize(row: models.OrientationSession, allowed_tool_ids: set[str] | None = None) -> dict:
    return {
        "session_id": row.session_id,
        "language": row.language,
        "counselor_id": row.counselor_id,
        "status": row.status,
        "messages": list(row.messages or []),
        "recommendations": [item for item in (row.recommendations or [])
                            if allowed_tool_ids is None or item.get("id") in allowed_tool_ids],
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "completed_at": row.completed_at,
    }


def _owned_session(db: Session, owner: str, session_id: str) -> models.OrientationSession:
    row = (
        db.query(models.OrientationSession)
        .filter(
            models.OrientationSession.session_id == session_id,
            models.OrientationSession.username == owner,
        )
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Orientation session not found")
    return row


def _latest(db: Session, owner: str, status: str | None = None):
    query = db.query(models.OrientationSession).filter(models.OrientationSession.username == owner)
    if status:
        query = query.filter(models.OrientationSession.status == status)
    return query.order_by(models.OrientationSession.updated_at.desc(), models.OrientationSession.created_at.desc()).first()


def _active_counselor(db: Session, counselor_id: int | None) -> models.Counselor | None:
    if counselor_id is None:
        return None
    counselor = personal_api.require_visible_counselor(db, counselor_id)
    if counselor is None:
        raise HTTPException(status_code=400, detail="Choose an active counselor")
    return counselor


def _tool_name(db: Session, owner: str, language: str) -> str:
    lang = normalize_language(language)
    started = build_resume(db, owner)["started"]
    return TOOL_NAMES[lang]["resume" if started else "first"]


def _welcome(language: str, counselor: models.Counselor | None, name: str | None = None) -> str:
    lang = normalize_language(language)
    base = WELCOME[lang].format(name=name or TOOL_NAMES[lang]["first"])
    if counselor is None:
        return base
    introductions = {
        "it": f"Hai scelto {counselor.name} come counselor. Sarà la sua voce ad accompagnarti in {name}. ",
        "en": f"You chose {counselor.name} as your counselor. Their voice will accompany you in {name}. ",
        "es": f"Has elegido a {counselor.name} como counselor. Su voz te acompañará en {name}. ",
        "fr": f"Vous avez choisi {counselor.name} comme counselor. Sa voix vous accompagnera dans {name}. ",
        "de": f"Du hast {counselor.name} als Counselor gewählt. Diese Stimme begleitet dich in {name}. ",
        "sv": f"Du har valt {counselor.name} som counselor. Den rösten följer dig i {name}. ",
    }
    return introductions[lang] + base


def _is_eligible_student(identity: dict) -> bool:
    return not identity.get("is_admin") and not identity.get("is_researcher") and not auth.is_teacher(identity.get("groups"))


def _has_legacy_activity(db: Session, owner: str) -> bool:
    return bool(
        db.query(models.QuestionnaireResult.id).filter(models.QuestionnaireResult.username == owner).first()
        or db.query(models.LearnerProfileRevision.id).filter(
            models.LearnerProfileRevision.username == owner,
            models.LearnerProfileRevision.source != "orientation",
        ).first()
        or db.query(models.ResultReading.id).filter(models.ResultReading.username == owner).first()
        or db.query(models.PersonalGoal.id).filter(models.PersonalGoal.username == owner).first()
    )


@router.get("/orientation/resume")
def orientation_resume(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Read-only cards and the dynamic name switch, computed from the student's own data."""
    return build_resume(db, _owner(current_user))


@router.get("/orientation/status")
def orientation_status(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    owner = _owner(current_user)
    latest = _latest(db, owner)
    in_progress = _latest(db, owner, "in_progress")
    completed = _latest(db, owner, "completed")
    eligible = _is_eligible_student(current_user)
    legacy_exempt = completed is None and _has_legacy_activity(db, owner)
    return {
        "eligible": eligible,
        "completed": completed is not None,
        "required": bool(eligible and completed is None and not legacy_exempt
                         and "bussola" in resolve_access(db, current_user)["tool_keys"]),
        "legacy_exempt": legacy_exempt,
        "in_progress_session_id": in_progress.session_id if in_progress else None,
        "latest_session_id": latest.session_id if latest else None,
    }


# Il pannello e' un riepilogo della sessione, non dell'ultimo turno. Prima
# `row.recommendations` veniva sostituito in blocco: la conversazione si
# accumulava e le schede no, cosi' lo strumento su cui lo studente aveva appena
# deciso di partire spariva appena il turno seguente ne nominava altri. Le nuove
# proposte entrano in testa, le vecchie scalano, e il totale resta tre — lo
# stesso tetto che _clean_analysis applica a un singolo turno.
MAX_RECOMMENDATIONS = 3


def _merged_recommendations(
    previous: list[dict] | None,
    incoming: list[dict[str, str]],
) -> list[dict]:
    if not incoming:
        return list(previous or [])
    merged: list[dict] = []
    seen: set[str] = set()
    for row in list(incoming) + list(previous or []):
        tool_id = str((row or {}).get("id") or "")
        if not tool_id or tool_id in seen:
            continue
        merged.append(row)
        seen.add(tool_id)
        if len(merged) == MAX_RECOMMENDATIONS:
            break
    return merged


def _apply_state_action(
    row: models.OrientationSession,
    previous: list[dict],
    analysis,
) -> None:
    row.recommendations = previous
    if analysis.state_action == "clear":
        row.recommendations = []
    elif analysis.state_action == "replace":
        row.recommendations = analysis.recommendations
    elif analysis.state_action == "merge":
        row.recommendations = _merged_recommendations(previous, analysis.recommendations)


def _turn_messages(history: list[dict], message: str, reply: str, response_id: str | None) -> list[dict]:
    assistant = {"role": "assistant", "content": reply}
    if response_id:
        assistant["response_id"] = response_id
    return (history + [{"role": "user", "content": message}, assistant])[-MAX_MESSAGES:]


def _create_response_candidate(db: Session, reply: str, language: str) -> str | None:
    return shared_response_memory.create_candidate(
        db, reply, "ORIENTATION", phase=language, language=language,
    )


@router.post("/orientation/sessions")
def start_orientation(
    payload: StartRequest,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    require_tool(db, current_user, "bussola")
    owner = _owner(current_user)
    counselor = _active_counselor(db, payload.counselor_id)
    if not payload.new_session:
        existing = _latest(db, owner, "in_progress")
        if existing is not None:
            if existing.counselor_id is None and counselor is not None:
                existing.counselor_id = counselor.id
                name = _tool_name(db, owner, existing.language)
                intro = _welcome(existing.language, counselor, name)
                messages = list(existing.messages or [])
                if messages and messages[0].get("content") == _welcome(existing.language, None, name):
                    messages[0] = {"role": "assistant", "content": intro}
                else:
                    messages.append({"role": "assistant", "content": intro})
                existing.messages = messages[-MAX_MESSAGES:]
                db.commit()
                db.refresh(existing)
            return _serialize(existing, _recommendable_tools(db, current_user))
    lang = normalize_language(payload.language)
    practice = requested_practice_notebook(db, current_user, payload.notebook_context, payload.practice_notebook_id)
    notebook = practice if practice is not None else latest_learner_profile(db, owner)
    opening = None
    if notebook is not None and isinstance(notebook.data, dict) and any(str(value or "").strip() for value in notebook.data.values()):
        opening = analyze_turn(
            db, f"Begin the {_tool_name(db, owner, lang)} conversation using the student context provided.", lang,
            counselor_id=counselor.id if counselor else None, username=owner, opening=True,
            practice_notebook=practice,
            allowed_tool_ids=_recommendable_tools(db, current_user),
            resume_overview=_resume_overview(db, owner, practice),
        )
    row = models.OrientationSession(
        session_id=str(uuid.uuid4()),
        username=owner,
        language=lang,
        counselor_id=counselor.id if counselor else None,
        status="in_progress",
        messages=[{"role": "assistant", "content": opening.reply if opening else _welcome(lang, counselor, _tool_name(db, owner, lang))}],
        recommendations=opening.recommendations[:1] if opening else [],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/orientation/sessions/{session_id}")
def get_orientation(
    session_id: str,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    return _serialize(_owned_session(db, _owner(current_user), session_id))


@router.post("/orientation/sessions/{session_id}/message")
def orientation_message(
    session_id: str,
    payload: MessageRequest,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    row = _owned_session(db, _owner(current_user), session_id)
    require_tool(db, current_user, "bussola")
    if row.status != "in_progress":
        raise HTTPException(status_code=409, detail="Orientation session already completed")
    history = list(row.messages or [])
    allowed = _recommendable_tools(db, current_user)
    previous = [item for item in (row.recommendations or []) if item.get("id") in allowed]
    practice = requested_practice_notebook(db, current_user, payload.notebook_context, payload.practice_notebook_id)
    analysis = analyze_turn(db, payload.message, payload.language, history, row.counselor_id, row.username,
                            current_recommendations=previous, response_format=payload.response_format,
                            practice_notebook=practice, allowed_tool_ids=allowed,
                            resume_overview=_resume_overview(db, row.username, practice))
    language = normalize_language(payload.language)
    response_id = _create_response_candidate(db, analysis.reply, language)
    row.language = language
    row.messages = _turn_messages(history, payload.message, analysis.reply, response_id)
    _apply_state_action(row, previous, analysis)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.post("/orientation/sessions/{session_id}/message/stream")
def orientation_message_stream(
    session_id: str,
    payload: MessageRequest,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Streaming variant of the orientation message.

    SSE events: {"display": full visible reply}, then {"done": true, "response",
    "session_id", "response_id", "status"}; the client then reloads the session
    for the recommendations, computed by the same code as the plain route.
    """
    row = _owned_session(db, _owner(current_user), session_id)
    require_tool(db, current_user, "bussola")
    if row.status != "in_progress":
        raise HTTPException(status_code=409, detail="Orientation session already completed")
    history = list(row.messages or [])
    allowed = _recommendable_tools(db, current_user)
    previous = [item for item in (row.recommendations or []) if item.get("id") in allowed]
    practice = requested_practice_notebook(db, current_user, payload.notebook_context, payload.practice_notebook_id)
    prepared = prepare_turn(db, payload.message, payload.language, history, row.counselor_id, row.username,
                            current_recommendations=previous, response_format=payload.response_format,
                            practice_notebook=practice, allowed_tool_ids=allowed,
                            resume_overview=_resume_overview(db, row.username, practice))
    language = normalize_language(payload.language)
    owner = _owner(current_user)
    # Release the read transaction but keep the request session for the write
    # after the stream, so the test override and the request lifecycle agree.
    db.commit()

    def event_gen():
        extractor = ReplyStreamExtractor()
        # Inline <think> blocks reach neither the screen nor the parser.
        splitter = ThinkStreamSplitter()

        def content(parts):
            for part in parts:
                if part["type"] == "content":
                    visible = extractor.feed(part["text"])
                    if visible is not None:
                        yield f"data: {_json.dumps({'display': visible})}\n\n"

        try:
            for item in prepared.service.stream_response(
                    prepared.message, prepared.system_prompt, "orientation",
                    max_tokens=1500, provider=prepared.provider, model=prepared.model,
                    history=prepared.history, json_mode=False):
                if isinstance(item, dict) and item.get("type") in {"usage", "reasoning"}:
                    continue
                text = item.get("text") if isinstance(item, dict) else item
                yield from content(splitter.feed(text or ""))
            yield from content(splitter.flush())
            analysis = parse_analysis(extractor.raw, prepared)
        except Exception as exc:  # noqa: BLE001 - every provider failure keeps the fallback
            logger.warning("Bussola stream non disponibile, uso fallback deterministico: %s", exc)
            analysis = prepared.fallback

        current = _owned_session(db, owner, session_id)
        response_id = _create_response_candidate(db, analysis.reply, language)
        current.language = language
        current.messages = _turn_messages(history, payload.message, analysis.reply, response_id)
        _apply_state_action(current, previous, analysis)
        db.commit()
        db.refresh(current)
        done = {
            "done": True,
            "response": analysis.reply,
            "session_id": current.session_id,
            "response_id": response_id,
            "status": current.status,
        }
        yield f"data: {_json.dumps(done)}\n\n"

    return StreamingResponse(
        heartbeat(event_gen()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("/orientation/sessions/{session_id}/complete")
def complete_orientation(
    session_id: str,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    row = _owned_session(db, _owner(current_user), session_id)
    require_tool(db, current_user, "bussola")
    if not row.recommendations:
        raise HTTPException(status_code=409, detail="Write at least one message before completing orientation")
    row.status = "completed"
    row.completed_at = datetime.now(UTC)
    db.commit()
    db.refresh(row)
    return _serialize(row)
