"""Class paths — Teacher management (Drafts).

Allows teachers to create and manage class paths composed of ordered steps
selected from the tools currently enabled for the class.
"""
from datetime import UTC, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import auth, database, institution_password, models, schemas
from ..class_access import class_enables, resolve_access
from ..class_tools import (
    ALWAYS_ON,
    PERSONAL_TOOL_KEYS,
    builtin_guided_paths,
    tool_catalog,
)
from ..path_step_types import (
    administration_target,
    apply_step_target,
    completion_evidence,
    forum_student_state,
    publication_problems,
    step_descriptor,
    validate_composition,
    validate_step_input,
)
from .groups import _username, _visible_group_query

router = APIRouter()
get_db = database.get_db


def _student_attempt_state(db, step, username):
    """Only exact, persisted attempts; never infer a plan step from a tool name."""
    from ..path_step_types import deep_dive_evidence
    from ..questionnaire_entry import latest_guided_entry
    from ..results_deep_dive import bound_result, existing_binding

    if step.step_type == "guided_results_chat":
        result = None if step.tool_key else bound_result(db, step, username)
        binding = existing_binding(db, step, username, result)
        if not binding:
            return None
        return "completed" if deep_dive_evidence(db, step, username, session_id=binding.session_id) else "in_progress"
    if step.step_type == "questionnaire_administration":
        entry = latest_guided_entry(db, step, username)
        if entry and db.query(models.FrozenSession.id).filter_by(username=username, session_id=entry["session_id"]).first():
            return "in_progress"
    if step.step_type == "assignment":
        work = db.query(models.AssignmentWork).filter_by(assignment_id=step.assignment_id, username=username).first()
        if work and work.submission is None and work.action_id:
            return "in_progress"
    return None


# Personal tools that do not support auto-detection (students self-mark as completed).
SELF_MARK_PERSONAL_KEYS = frozenset({
    "actions",
    "timeline",
    "portfolio",
    "flashcards",
    "cards",
    "comparison",
    "assistant",
})

# Personal tools that support auto-detection.
AUTO_DETECT_PERSONAL_KEYS = frozenset({
    "bussola",
    "tavolo",
    "goals",
    "pqbl",
})

TOOL_START_HREFS = {
    "tavolo": "/profilo/tavolo",
    "goals": "/profilo/obiettivi",
    "actions": "/profilo/azioni",
    "timeline": "/profilo/timeline",
    "portfolio": "/profilo/portfolio",
    "pqbl": "/profilo/pqbl",
    "flashcards": "/profilo/flashcard",
    "cards": "/profilo/carte",
    "comparison": "/profilo/confronto",
    "bussola": "/filo",
    "assistant": "/assistente",
}


def get_tool_start_href(tool_key: str) -> str:
    key_lower = (tool_key or "").strip().lower()
    if key_lower in TOOL_START_HREFS:
        return TOOL_START_HREFS[key_lower]
    return f"/?start={tool_key}"


def is_tool_available_for_class(db: Session, group_id: int, tool_key: str) -> bool:
    """Check whether a tool is active and enabled for the given class.

    The class rule is the access resolver's (`class_access`), so the paths tab
    and the student view agree with /user/access (bug 838e6852).
    """
    key_lower = (tool_key or "").strip().lower()
    if key_lower in ALWAYS_ON:
        return True
    if key_lower in PERSONAL_TOOL_KEYS:
        canonical = key_lower
    elif key_lower.upper() in builtin_guided_paths(db):
        canonical = key_lower.upper()
    else:
        instrument = (
            db.query(models.Instrument)
            .filter(func.lower(models.Instrument.code) == key_lower)
            .first()
        )
        if not instrument or not instrument.is_active or instrument.target_audience != "student":
            return False
        canonical = instrument.code
    return class_enables(db.get(models.ClassSettings, group_id), canonical)


def _require_visible_group(db: Session, identity, group_id: int, *, for_update: bool = False) -> models.StudentGroup:
    query = _visible_group_query(db, identity).filter(models.StudentGroup.id == group_id)
    if for_update:
        query = query.populate_existing().with_for_update()
    group = query.first()
    if not group:
        raise HTTPException(status_code=403, detail="Class path access denied")
    return group


def _require_visible_path(
    db: Session,
    identity,
    path_id: int,
    *,
    for_update: bool = False,
) -> models.ClassPath:
    query = db.query(models.ClassPath).filter(models.ClassPath.id == path_id)
    if for_update:
        query = query.populate_existing().with_for_update()
    path = query.first()
    if not path:
        raise HTTPException(status_code=403, detail="Class path access denied")
    _require_visible_group(db, identity, path.group_id, for_update=for_update)
    return path


def is_auto_detect_tool(db: Session, tool_key: str) -> bool:
    """Check whether a tool supports automatic completion detection (plan §4.2)."""
    key_lower = tool_key.lower()
    if key_lower in SELF_MARK_PERSONAL_KEYS:
        return False
    if key_lower in AUTO_DETECT_PERSONAL_KEYS:
        return True
    if tool_key.upper() == "IDEA" or tool_key.upper() in builtin_guided_paths(db):
        return True
    instrument = db.query(models.Instrument).filter(models.Instrument.code == tool_key).first()
    if instrument:
        return True
    return False


def get_class_enabled_tool_keys(db: Session, group_id: int) -> set[str]:
    """Return tool keys currently enabled for the class (excluding always_on tools)."""
    settings = db.get(models.ClassSettings, group_id)
    disabled_keys = settings.disabled_tool_keys if settings else []
    catalog = tool_catalog(db, disabled_keys)
    return {
        row["key"] for row in catalog
        if row["enabled"] and not row.get("always_on", False) and row["key"] not in ALWAYS_ON
    }


def _serialize_step(db: Session, step: models.ClassPathStep) -> dict:
    descriptor = step_descriptor(db, db.get(models.ClassPath, step.path_id), step)
    auto = descriptor["auto_detect"]
    return {
        "step_type": step.step_type,
        "administration_plan_id": step.administration_plan_id,
        "results_step_id": step.results_step_id,
        "assignment_id": step.assignment_id,
        "topic_id": step.topic_id,
        "meeting_id": step.meeting_id,
        "follows_step_id": None,
        "active_from": step.active_from,
        "target_summary": descriptor["target_summary"],
        "availability_reason": descriptor["availability_reason"],
        "id": step.id,
        "path_id": step.path_id,
        "position": step.position,
        "tool_key": step.tool_key,
        "title": step.title,
        "instructions": step.instructions,
        "due_date": step.due_date.isoformat() if step.due_date else None,
        "scheduled_date": step.scheduled_date.isoformat() if step.scheduled_date else None,
        "auto_detect": auto,
        "can_self_mark": not auto,
        "pending_config": step.pending_config,
        "template_step_id": step.template_step_id,
    }


def _serialize_path(db: Session, path: models.ClassPath, *, include_steps: bool = True) -> dict:
    steps_query = (
        db.query(models.ClassPathStep)
        .filter(
            models.ClassPathStep.path_id == path.id,
            models.ClassPathStep.removed_at.is_(None),
        )
        .order_by(models.ClassPathStep.position.asc(), models.ClassPathStep.id.asc())
    )
    steps = steps_query.all() if include_steps else []
    return {
        "id": path.id,
        "group_id": path.group_id,
        "title": path.title,
        "description": path.description,
        "mode": "recommended",
        "status": path.status,
        "published_at": path.published_at.isoformat() if path.published_at else None,
        "created_by": path.created_by,
        "revision": path.revision,
        "steps": [_serialize_step(db, s) for s in steps] if include_steps else [],
        "steps_count": len(steps) if include_steps else steps_query.count(),
        "created_at": path.created_at.isoformat() if path.created_at else None,
        "updated_at": path.updated_at.isoformat() if path.updated_at else None,
        "archived_at": path.archived_at.isoformat() if path.archived_at else None,
        "template_id": path.template_id,
        "template_revision": path.template_revision,
    }


def _active_steps(db: Session, path_id: int) -> list[models.ClassPathStep]:
    return (
        db.query(models.ClassPathStep)
        .filter(
            models.ClassPathStep.path_id == path_id,
            models.ClassPathStep.removed_at.is_(None),
        )
        .order_by(models.ClassPathStep.position.asc(), models.ClassPathStep.id.asc())
        .all()
    )


def _load_marks(
    db: Session,
    step_ids: list[int],
    usernames: list[str],
) -> dict[tuple[int, str], dict[str, models.ClassPathProgress]]:
    """Explicit marks keyed by (step_id, username), then by source."""
    if not step_ids or not usernames:
        return {}
    rows = (
        db.query(models.ClassPathProgress)
        .filter(
            models.ClassPathProgress.step_id.in_(step_ids),
            models.ClassPathProgress.username.in_(usernames),
        )
        .all()
    )
    marks: dict[tuple[int, str], dict[str, models.ClassPathProgress]] = {}
    for row in rows:
        marks.setdefault((row.step_id, row.username), {})[row.source] = row
    return marks


def _resolve_cells(
    db: Session,
    path: models.ClassPath,
    steps: list[models.ClassPathStep],
    username: str,
    *,
    available: dict[int, bool],
    auto: dict[int, bool],
    marks: dict[tuple[int, str], dict[str, models.ClassPathProgress]],
) -> tuple[list[dict], int, int, Optional[int]]:
    """Resolve one student's steps; returns (cells, done, total, next_step_id).

    Resolution per step: teacher mark > student mark > automatic evidence >
    not done (plan §4.2). Unavailable steps are excluded from the ratio.
    """
    cells = []
    for step in steps:
        by_source = marks.get((step.id, username), {})
        teacher = by_source.get("teacher")
        mark = None
        evidence = None
        if not available[step.id]:
            state, source = "unavailable", None
        else:
            mark = teacher or (by_source.get("student") if step.step_type in ("tool", "forum") else None)
            if mark:
                state, source = mark.state, mark.source
            elif auto[step.id] and (evidence := completion_evidence(db, path, step, username)):
                state, source = "done", "automatic"
            else:
                state, source = "not_done", None
        cells.append({"step": step, "state": state, "source": source, "mark": mark, "teacher": teacher, "evidence": evidence})

    available_cells = [c for c in cells if c["state"] != "unavailable"]
    next_step_id = next((c["step"].id for c in available_cells if c["state"] != "done"), None)

    done = sum(1 for c in available_cells if c["state"] == "done")
    return cells, done, len(available_cells), next_step_id


# --- Class path management endpoints (Teacher / Researcher / Admin) ---


@router.get("/teacher/groups/{group_id}/paths")
async def list_class_paths(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """List all paths for a class (drafts, published, archived)."""
    _require_visible_group(db, current_user, group_id)
    paths = (
        db.query(models.ClassPath)
        .filter(models.ClassPath.group_id == group_id)
        .order_by(models.ClassPath.created_at.desc())
        .all()
    )
    return [_serialize_path(db, p, include_steps=True) for p in paths]


@router.post("/teacher/groups/{group_id}/paths")
async def create_class_path(
    group_id: int,
    payload: schemas.ClassPathCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Create a new class path draft."""
    _require_visible_group(db, current_user, group_id, for_update=True)
    title = (payload.title or "").strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title is required")
    mode = payload.mode or "recommended"
    if mode not in ("recommended", "strict"):
        raise HTTPException(status_code=422, detail="Mode must be 'recommended' or 'strict'")

    path = models.ClassPath(
        group_id=group_id,
        title=title,
        description=(payload.description or "").strip() or None,
        mode="recommended",
        status="draft",
        created_by=_username(current_user) or "",
        revision=1,
    )
    db.add(path)
    db.commit()
    db.refresh(path)
    return _serialize_path(db, path)


@router.get("/teacher/paths/{path_id}")
async def get_class_path(
    path_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Retrieve details for a class path including active ordered steps."""
    path = _require_visible_path(db, current_user, path_id)
    return _serialize_path(db, path, include_steps=True)


@router.put("/teacher/paths/{path_id}")
async def update_class_path(
    path_id: int,
    payload: schemas.ClassPathUpdate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Update metadata and steps for a class path (with revision check and tool validation)."""
    path = _require_visible_path(db, current_user, path_id, for_update=True)

    if payload.revision != path.revision:
        raise HTTPException(status_code=409, detail="Class path revision mismatch")

    title = (payload.title or "").strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title is required")

    mode = payload.mode or "recommended"
    if mode not in ("recommended", "strict"):
        raise HTTPException(status_code=422, detail="Mode must be 'recommended' or 'strict'")

    for step_input in payload.steps:
        validate_step_input(db, path, step_input)
    validate_composition(db, path, payload.steps)
    ids = [row.id for row in payload.steps if row.id is not None]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "duplicate_step_id")
    # Validate every identity before mutating any row.
    for value in payload.steps:
        if value.id is not None:
            step = db.query(models.ClassPathStep).filter_by(id=value.id, path_id=path.id).first()
            if not step:
                raise HTTPException(422, "step_path_mismatch")
            from ..path_step_types import target_identity
            if step.active_from is not None and target_identity(step) != target_identity(value):
                raise HTTPException(409, "activated_step_target_immutable")

    # Manage steps: soft-remove missing IDs and reorder by array index
    existing_steps = (
        db.query(models.ClassPathStep)
        .filter(
            models.ClassPathStep.path_id == path.id,
            models.ClassPathStep.removed_at.is_(None),
        )
        .all()
    )
    existing_by_id = {s.id: s for s in existing_steps}
    submitted_ids = {s.id for s in payload.steps if s.id is not None}

    # A deliberate questionnaire replacement keeps the source step/results as
    # history, but closes its collection. Validate every replacement before writes.
    replacements = []
    seen_sources = set()
    for value in payload.steps:
        source_id = getattr(value, "replaces_step_id", None)
        if source_id is None:
            continue
        source = existing_by_id.get(source_id)
        if (value.id is not None or source is None or source_id in submitted_ids or source_id in seen_sources
                or source.step_type != "questionnaire_administration"
                or source.administration_plan_id == value.administration_plan_id):
            raise HTTPException(422, "administration_replacement_invalid")
        seen_sources.add(source_id)
        replacements.append((source, value.administration_plan_id))
    locked_plans = {}
    if replacements:
        from .administration_plans import _responses_count
        plan_ids = {source.administration_plan_id for source, _ in replacements} | {target for _, target in replacements}
        locked_plans = {row.id: row for row in db.query(models.AdministrationPlan).filter(
            models.AdministrationPlan.id.in_(plan_ids)).order_by(models.AdministrationPlan.id)
            .populate_existing().with_for_update().all()}
        for source, target_id in replacements:
            previous = locked_plans.get(source.administration_plan_id)
            target = locked_plans.get(target_id)
            if not previous or previous.group_id != path.group_id or previous.status == "archived":
                raise HTTPException(409, "administration_revision_conflict")
            if (not target or target.group_id != path.group_id or target.status not in {"planned", "active"}
                    or _responses_count(db, target_id)
                    or db.query(models.ClassPathStep.id).filter_by(administration_plan_id=target_id).first()):
                raise HTTPException(409, "administration_replacement_not_clean")
        if len({target for _, target in replacements}) != len(replacements):
            raise HTTPException(422, "administration_replacement_invalid")
        if {source.administration_plan_id for source, _ in replacements} & {target for _, target in replacements}:
            raise HTTPException(422, "administration_replacement_invalid")
    for source, _ in replacements:
        previous = locked_plans[source.administration_plan_id]
        previous.status = "archived"
        previous.revision += 1

    # A not-yet-created questionnaire may be removed independently of its
    # pending analysis: keep the instrument and let the student choose a result.
    for value in payload.steps:
        if value.step_type != "pending":
            continue
        step = existing_by_id.get(value.id)
        config = step.pending_config or {} if step else {}
        source_id = config.get("results_step_id")
        if config.get("kind") == "guided_results_chat" and source_id and source_id not in submitted_ids:
            source = db.get(models.ClassPathStep, source_id)
            if source.step_type == "pending":
                code = (source.pending_config or {})["instrument_code"]
            else:
                code = db.get(models.AdministrationPlan, source.administration_plan_id).instrument_code
            step.pending_config = {"kind": "guided_results_chat", "tool_key": code}

    # Soft-remove omitted steps
    for s in existing_steps:
        if s.id not in submitted_ids:
            s.removed_at = func.now()

    # Allocate questionnaire steps first so a legacy result reference may point
    # either way in the display order, including within one save.
    new_sources = {}
    for index, value in enumerate(payload.steps):
        if value.step_type == "questionnaire_administration" and value.id is None:
            source = models.ClassPathStep(path_id=path.id, position=index + 1,
                step_type=value.step_type, administration_plan_id=value.administration_plan_id,
                active_from=datetime.now(UTC) if path.status == "published" else None)
            db.add(source)
            db.flush()
            new_sources[index] = source

    placed = []
    for position, step_input in enumerate(payload.steps, start=1):
        if step_input.step_type == "guided_results_chat" and step_input.results_from is not None:
            source_input = payload.steps[step_input.results_from]
            source_id = source_input.id or new_sources[step_input.results_from].id
            step_input = step_input.model_copy(update={"results_step_id": source_id, "results_from": None})
        if position - 1 in new_sources:
            step_input = step_input.model_copy(update={"id": new_sources[position - 1].id})
            existing_by_id[step_input.id] = new_sources[position - 1]
        step_title = (step_input.title or "").strip() or None
        step_instructions = (step_input.instructions or "").strip() or None
        if step_input.id is not None and step_input.id in existing_by_id:
            step = existing_by_id[step_input.id]
            step.position = position
            apply_step_target(step, step_input)
            step.title = step_title
            step.instructions = step_instructions
            step.due_date = step_input.due_date
            step.scheduled_date = step_input.scheduled_date
            placed.append(step)
        elif step_input.id is not None:
            # Check if the step belongs to this path and was previously removed
            archived_step = (
                db.query(models.ClassPathStep)
                .filter(models.ClassPathStep.id == step_input.id, models.ClassPathStep.path_id == path.id)
                .first()
            )
            if archived_step:
                archived_step.removed_at = None
                archived_step.position = position
                apply_step_target(archived_step, step_input)
                if archived_step.active_from is None and path.status == "published":
                    archived_step.active_from = datetime.now(UTC)
                archived_step.title = step_title
                archived_step.instructions = step_instructions
                archived_step.due_date = step_input.due_date
                archived_step.scheduled_date = step_input.scheduled_date
                placed.append(archived_step)
            else:
                raise HTTPException(status_code=422, detail=f"Step ID {step_input.id} does not belong to this path")
        else:
            new_step = models.ClassPathStep(
                path_id=path.id,
                position=position,
                step_type=step_input.step_type,
                tool_key=step_input.tool_key if step_input.step_type in ("tool", "guided_chat", "guided_results_chat") else None,
                administration_plan_id=step_input.administration_plan_id if step_input.step_type == "questionnaire_administration" else None,
                results_step_id=step_input.results_step_id if step_input.step_type == "guided_results_chat" else None,
                assignment_id=step_input.assignment_id if step_input.step_type == "assignment" else None,
                topic_id=step_input.topic_id if step_input.step_type == "forum" else None,
                meeting_id=step_input.meeting_id if step_input.step_type == "meeting" else None,
                active_from=datetime.now(UTC) if path.status == "published" else None,
                title=step_title,
                instructions=step_instructions,
                due_date=step_input.due_date,
                scheduled_date=step_input.scheduled_date,
            )
            db.add(new_step)
            placed.append(new_step)

    # Retire historical follow-up links when saving. Display order is independent.
    for step in placed:
        step.follows_step_id = None

    path.title = title
    path.description = (payload.description or "").strip() or None
    path.mode = "recommended"
    path.revision += 1
    db.commit()
    db.refresh(path)
    return _serialize_path(db, path, include_steps=True)


def _require_lifecycle_revision(path: models.ClassPath, payload: Optional[schemas.ClassPathLifecycle]) -> None:
    # Older clients send no body; when a revision is sent it must be current.
    if payload is not None and payload.revision is not None and payload.revision != path.revision:
        raise HTTPException(status_code=409, detail="Class path revision mismatch")


def _go_live(db: Session, path: models.ClassPath, identity) -> None:
    """Shared by publish and restore: create the class objects of steps applied
    from a template, validate every step, then activate new ones.

    Nothing is written when any step is blocked; steps that are already active
    keep their first activation time, so earlier evidence keeps its meaning.
    """
    from ..path_templates import materialize_pending
    steps = _active_steps(db, path.id)
    problems = materialize_pending(db, path, steps, identity)
    problems += [row for row in publication_problems(db, path, steps)
                 if row["step_id"] not in {problem["step_id"] for problem in problems}]
    problems.sort(key=lambda row: row["position"])
    if problems:
        # Objects created for other pending steps must not survive a blocked publication.
        db.rollback()
        raise HTTPException(409, {"code": "path_publication_blocked", "problems": problems})
    activation = datetime.now(UTC)
    for step in steps:
        if step.active_from is None:
            step.active_from = activation
    path.status = "published"
    if path.published_at is None:
        path.published_at = activation
    path.archived_at = None


@router.post("/teacher/paths/{path_id}/publish")
async def publish_class_path(
    path_id: int,
    payload: Optional[schemas.ClassPathLifecycle] = None,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Publish a class path after validating every step (published_at is set once)."""
    path = _require_visible_path(db, current_user, path_id, for_update=True)
    _require_lifecycle_revision(path, payload)
    _go_live(db, path, current_user)
    path.revision += 1
    db.commit()
    db.refresh(path)
    return _serialize_path(db, path, include_steps=True)


@router.post("/teacher/paths/{path_id}/archive")
async def archive_class_path(
    path_id: int,
    payload: Optional[schemas.ClassPathLifecycle] = None,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Archive a class path; steps, activation times and progress are kept."""
    path = _require_visible_path(db, current_user, path_id, for_update=True)
    _require_lifecycle_revision(path, payload)
    path.status = "archived"
    path.archived_at = func.now()
    path.revision += 1
    db.commit()
    db.refresh(path)
    return _serialize_path(db, path, include_steps=True)


@router.post("/teacher/paths/{path_id}/restore")
async def restore_class_path(
    path_id: int,
    payload: Optional[schemas.ClassPathLifecycle] = None,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Restore an archived class path to its previous status.

    A path that was published goes live again through the same validation as
    publication, which also activates the steps added while it was archived.
    """
    path = _require_visible_path(db, current_user, path_id, for_update=True)
    _require_lifecycle_revision(path, payload)
    if path.published_at is None:
        path.status = "draft"
        path.archived_at = None
    else:
        _go_live(db, path, current_user)
    path.revision += 1
    db.commit()
    db.refresh(path)
    return _serialize_path(db, path, include_steps=True)


@router.delete("/teacher/paths/{path_id}")
async def delete_class_path(
    path_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Permanently delete a class path draft."""
    path = _require_visible_path(db, current_user, path_id, for_update=True)
    step_ids = [
        s.id for s in db.query(models.ClassPathStep.id).filter(models.ClassPathStep.path_id == path.id).all()
    ]
    if step_ids:
        db.query(models.ClassPathProgress).filter(models.ClassPathProgress.step_id.in_(step_ids)).delete(
            synchronize_session=False
        )
    db.query(models.ClassPathStep).filter(models.ClassPathStep.path_id == path.id).delete()
    db.delete(path)
    db.commit()
    return {"ok": True, "deleted": path_id}


def _require_published(path: models.ClassPath) -> None:
    if path.published_at is None:
        raise HTTPException(status_code=422, detail="Class path is not published")


def _teacher_cell(cell: dict) -> dict:
    # The teacher's own mark stays visible on locked or unavailable cells.
    teacher = cell["teacher"]
    mark = teacher or cell["mark"]
    return {
        "completion_kind": cell["evidence"]["kind"] if cell["evidence"] else None,
        "completion_at": cell["evidence"]["at"] if cell["evidence"] else None,
        "step_id": cell["step"].id,
        "state": cell["state"],
        "source": cell["source"],
        "at": mark.created_at.isoformat() if mark and mark.created_at else None,
        "actor": mark.actor_username if mark else None,
        "reason": mark.reason if mark else None,
        "teacher_state": teacher.state if teacher else None,
    }


def _path_context(db: Session, path: models.ClassPath, usernames: list[str]):
    steps = _active_steps(db, path.id)
    descriptors = {s.id: step_descriptor(db, path, s) for s in steps}
    available = {s.id: descriptors[s.id]["available"] for s in steps}
    auto = {s.id: descriptors[s.id]["auto_detect"] for s in steps}
    marks = _load_marks(db, [s.id for s in steps], usernames)
    return steps, available, auto, marks


@router.get("/teacher/paths/{path_id}/progress")
async def get_class_path_progress(
    path_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Students × steps matrix of a published path; current members only (plan §5.2)."""
    path = _require_visible_path(db, current_user, path_id)
    _require_published(path)

    usernames = [
        row.username
        for row in db.query(models.GroupMembership.username)
        .filter(models.GroupMembership.group_id == path.group_id)
        .distinct()
        .order_by(models.GroupMembership.username)
        .all()
    ]
    names = dict(
        db.query(models.UserDisplayName.username, models.UserDisplayName.display_name)
        .filter(models.UserDisplayName.username.in_(usernames))
        .all()
    ) if usernames else {}
    steps, available, auto, marks = _path_context(db, path, usernames)

    done_count = {s.id: 0 for s in steps}
    students = []
    for username in usernames:
        cells, done, total, _next = _resolve_cells(
            db, path, steps, username, available=available, auto=auto, marks=marks)
        for cell in cells:
            if cell["state"] == "done":
                done_count[cell["step"].id] += 1
        students.append({
            "username": username,
            "display_name": names.get(username) or username,
            "cells": [_teacher_cell(c) for c in cells],
            "done": done,
            "total": total,
        })

    return {
        "path_id": path.id,
        "group_id": path.group_id,
        "title": path.title,
        "mode": "recommended",
        "status": path.status,
        "published_at": path.published_at.isoformat() if path.published_at else None,
        "steps": [
            {**_serialize_step(db, s), "available": available[s.id], "done_count": done_count[s.id]}
            for s in steps
        ],
        "students": students,
    }


@router.get("/teacher/paths/{path_id}/steps/{step_id}/attempts/{username}")
async def get_student_step_attempts(
    path_id: int,
    step_id: int,
    username: str,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Every attempt of one student on one step, the counted one marked; no answers or transcripts."""
    from ..path_activity import activity_attempts
    path = _require_visible_path(db, current_user, path_id)
    _require_published(path)
    step = db.query(models.ClassPathStep).filter(
        models.ClassPathStep.id == step_id,
        models.ClassPathStep.path_id == path.id,
        models.ClassPathStep.removed_at.is_(None),
    ).first()
    if not step:
        raise HTTPException(status_code=404, detail="Class path step not found")
    if not db.query(models.GroupMembership.id).filter(
        models.GroupMembership.group_id == path.group_id, models.GroupMembership.username == username
    ).first():
        raise HTTPException(status_code=404, detail="Student is not a member of this class")
    return [{key: row[key] for key in ("session_id", "started_at", "state", "counted")}
            for row in activity_attempts(db, step, username)]


@router.put("/teacher/paths/{path_id}/steps/{step_id}/progress/{username}")
async def override_class_path_progress(
    path_id: int,
    step_id: int,
    username: str,
    payload: schemas.ClassPathProgressOverride,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Teacher mark/unmark of a step for one student, or `clear` to drop the override."""
    path = _require_visible_path(db, current_user, path_id, for_update=True)
    _require_published(path)

    step = (
        db.query(models.ClassPathStep)
        .filter(
            models.ClassPathStep.id == step_id,
            models.ClassPathStep.path_id == path.id,
            models.ClassPathStep.removed_at.is_(None),
        )
        .first()
    )
    if not step:
        raise HTTPException(status_code=404, detail="Class path step not found")
    member = (
        db.query(models.GroupMembership.id)
        .filter(models.GroupMembership.group_id == path.group_id, models.GroupMembership.username == username)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Student is not a member of this class")
    if payload.state != "clear" and not step_descriptor(db, path, step)["available"]:
        raise HTTPException(status_code=422, detail="Tool is not available")

    row = (
        db.query(models.ClassPathProgress)
        .filter(
            models.ClassPathProgress.step_id == step.id,
            models.ClassPathProgress.username == username,
            models.ClassPathProgress.source == "teacher",
        )
        .first()
    )
    if payload.state == "clear":
        if row:
            db.delete(row)
    else:
        if not row:
            row = models.ClassPathProgress(step_id=step.id, username=username, source="teacher")
            db.add(row)
        row.state = payload.state
        row.actor_username = _username(current_user) or ""
        row.reason = (payload.reason or "").strip() or None
        row.created_at = func.now()
    db.commit()

    steps, available, auto, marks = _path_context(db, path, [username])
    cells, _done, _total, _next = _resolve_cells(
        db, path, steps, username, available=available, auto=auto, marks=marks)
    cell = next(c for c in cells if c["step"].id == step.id)
    return {"username": username, **_teacher_cell(cell)}


# --- Student endpoints (/user/paths) ---


@router.get("/user/paths", response_model=list[schemas.StudentClassPath])
async def list_student_class_paths(
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Return published class paths for the current user's active classes (plan §5.2)."""
    username = _username(current_user)
    if not username:
        return []

    active_groups = (
        db.query(models.StudentGroup)
        .join(models.GroupMembership, models.GroupMembership.group_id == models.StudentGroup.id)
        .filter(
            models.GroupMembership.username == username,
            models.StudentGroup.is_active.is_(True),
        )
        .all()
    )
    if not active_groups:
        return []

    group_map = {g.id: g.name for g in active_groups}
    group_ids = list(group_map.keys())

    paths = (
        db.query(models.ClassPath)
        .filter(
            models.ClassPath.group_id.in_(group_ids),
            models.ClassPath.status == "published",
        )
        .order_by(models.ClassPath.created_at.desc())
        .all()
    )

    access = resolve_access(db, current_user)
    user_tools = set(access.get("tool_keys", []))
    user_tools_lower = {t.lower() for t in user_tools}

    result = []
    from ..path_activity import student_activity
    for path in paths:
        steps = _active_steps(db, path.id)
        descriptors = {s.id: step_descriptor(db, path, s) for s in steps}
        # The forum follows its own class setting only (checked by the
        # descriptor), never the union of the student's classes or tool view;
        # a meeting (#175) follows class membership only.
        available = {s.id: descriptors[s.id]["available"] and (
                     s.step_type in ("forum", "meeting")
                     or (descriptors[s.id]["instrument_code"] or "").lower() in user_tools_lower) for s in steps}
        auto = {s.id: descriptors[s.id]["auto_detect"] for s in steps}
        marks = _load_marks(db, [s.id for s in steps], [username])
        cells, done, total, next_step_id = _resolve_cells(
            db, path, steps, username, available=available, auto=auto, marks=marks)
        activities = {step.id: student_activity(db, path, step, username, descriptors[step.id])
                      for step in steps if available[step.id]}
        running = [(step_id, activity["current"]) for step_id, activity in activities.items()
                   if activity["current"] and activity["current"]["state"] == "in_progress"]
        if running:
            next_step_id = max(running, key=lambda item: item[1]["started_at"] or "")[0]

        result.append({
            "id": path.id,
            "group_id": path.group_id,
            "group_name": group_map.get(path.group_id, ""),
            "title": path.title,
            "description": path.description,
            "mode": "recommended",
            "steps": [
                {
                    **_serialize_step(db, cell["step"]),
                    "completion_kind": cell["evidence"]["kind"] if cell["evidence"] else None,
                    "completion_at": cell["evidence"]["at"] if cell["evidence"] else None,
                    "id": cell["step"].id,
                    "tool_key": cell["step"].tool_key,
                    "title": cell["step"].title,
                    "instructions": cell["step"].instructions,
                    "due_date": cell["step"].due_date,
                    # A step the class offers but this student's tool access excludes
                    # still says why it is unavailable.
                    "availability_reason": descriptors[cell["step"].id]["availability_reason"]
                    or (None if available[cell["step"].id] else "tool_unavailable"),
                    "state": cell["state"],
                    "attempt_state": _student_attempt_state(db, cell["step"], username) if available[cell["step"].id] else None,
                    "activity": activities.get(cell["step"].id),
                    "source": cell["source"],
                    "start_href": descriptors[cell["step"].id]["start_href"],
                    "can_self_mark": available[cell["step"].id] and not auto[cell["step"].id] and (
                        cell["step"].step_type != "forum" or cell["source"] != "teacher"),
                    "forum_state": forum_student_state(db, path, cell["step"], username)
                    if cell["step"].step_type == "forum" and available[cell["step"].id] else None,
                }
                for cell in cells
            ],
            "next_step_id": next_step_id,
            "done": done,
            "total": total,
        })

    return result


def _require_student_step_access(
    db: Session,
    identity,
    path_id: int,
    step_id: int,
) -> tuple[models.ClassPath, models.ClassPathStep]:
    username = _username(identity)
    if not username:
        raise HTTPException(status_code=403, detail="Class path access denied")

    path = db.get(models.ClassPath, path_id)
    if not path or path.status != "published":
        raise HTTPException(status_code=403, detail="Class path access denied")

    membership = (
        db.query(models.GroupMembership)
        .join(models.StudentGroup, models.StudentGroup.id == models.GroupMembership.group_id)
        .filter(
            models.GroupMembership.group_id == path.group_id,
            models.GroupMembership.username == username,
            models.StudentGroup.is_active.is_(True),
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=403, detail="Class path access denied")

    step = (
        db.query(models.ClassPathStep)
        .filter(
            models.ClassPathStep.id == step_id,
            models.ClassPathStep.path_id == path.id,
            models.ClassPathStep.removed_at.is_(None),
        )
        .first()
    )
    if not step:
        raise HTTPException(status_code=404, detail="Class path step not found")

    if not step_descriptor(db, path, step)["available"]:
        raise HTTPException(status_code=422, detail="Tool is not available")

    if step.step_type != "forum" and (step.step_type != "tool" or is_auto_detect_tool(db, step.tool_key)):
        raise HTTPException(
            status_code=422,
            detail="Step has automatic completion and cannot be self-marked",
        )

    return path, step


@router.post("/user/paths/{path_id}/steps/{step_id}/done", response_model=schemas.ClassPathProgressResponse)
async def mark_step_done(
    path_id: int,
    step_id: int,
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a class path step as completed by the student."""
    username = _username(current_user)
    _path, step = _require_student_step_access(db, current_user, path_id, step_id)

    prog = (
        db.query(models.ClassPathProgress)
        .filter(
            models.ClassPathProgress.step_id == step.id,
            models.ClassPathProgress.username == username,
            models.ClassPathProgress.source == "student",
        )
        .first()
    )
    if prog:
        prog.state = "done"
        prog.created_at = func.now()
        prog.actor_username = username
    else:
        prog = models.ClassPathProgress(
            step_id=step.id,
            username=username,
            state="done",
            source="student",
            actor_username=username,
        )
        db.add(prog)

    db.commit()
    return {"ok": True, "step_id": step.id, "state": "done", "source": "student"}


@router.delete("/user/paths/{path_id}/steps/{step_id}/done", response_model=schemas.ClassPathProgressResponse)
async def unmark_step_done(
    path_id: int,
    step_id: int,
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Remove student self-mark completion for a class path step."""
    username = _username(current_user)
    _path, step = _require_student_step_access(db, current_user, path_id, step_id)

    prog = (
        db.query(models.ClassPathProgress)
        .filter(
            models.ClassPathProgress.step_id == step.id,
            models.ClassPathProgress.username == username,
            models.ClassPathProgress.source == "student",
        )
        .first()
    )
    if prog:
        db.delete(prog)
        db.commit()

    return {"ok": True, "step_id": step.id, "state": "not_done", "source": None}



def require_step_launch(db, identity, path_id, step_id, *, for_update=False):
    """Authorization seam shared by independent step launches and entry writers."""
    username = _username(identity)
    query = db.query(models.ClassPath).filter_by(id=path_id, status="published")
    if for_update:
        query = query.populate_existing().with_for_update()
    path = query.first()
    if not username or not path:
        raise HTTPException(403, "class_path_access_denied")
    group = db.get(models.StudentGroup, path.group_id)
    if not group or not group.is_active or not db.query(models.GroupMembership.id).filter_by(group_id=group.id, username=username).first():
        raise HTTPException(403, "class_path_access_denied")
    steps, available, _auto, _marks = _path_context(db, path, [username])
    step = next((row for row in steps if row.id == step_id), None)
    if not step:
        raise HTTPException(404, "class_path_step_not_found")
    descriptor = step_descriptor(db, path, step)
    if not available[step.id]:
        raise HTTPException(409, descriptor["availability_reason"])
    if step.step_type != "forum":
        # The forum descriptor already applied this class's own forum setting.
        from ..class_access import require_tool
        require_tool(db, identity, descriptor["instrument_code"])
    return path, step, descriptor


@router.get("/user/paths/{path_id}/steps/{step_id}/activity")
async def get_activity(path_id: int, step_id: int, current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..path_activity import student_activity
    path, step, descriptor = require_step_launch(db, current_user, path_id, step_id)
    next_analysis = db.query(models.ClassPathStep).filter_by(path_id=path.id, results_step_id=step.id, removed_at=None).first()
    return {"path_id": path.id, "step_id": step.id, "title": step.title or descriptor.get("instrument_code") or path.title,
            "path_title": path.title, "position": step.position, "instrument_code": descriptor["instrument_code"],
            "next_href": f"/profilo/piani-operativi/{path.id}/{next_analysis.id}" if next_analysis else None,
            **student_activity(db, path, step, current_user["username"], descriptor, include_data=True)}


@router.post("/user/paths/{path_id}/steps/{step_id}/attempts")
async def create_activity_attempt(path_id: int, step_id: int, payload: schemas.PathActivityStart,
                                  current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..path_activity import start_attempt
    return start_attempt(db, current_user, path_id, step_id, payload.attempt_id, new_attempt=payload.new_attempt)


@router.put("/user/paths/{path_id}/steps/{step_id}/counted-attempt")
async def choose_counted_attempt(path_id: int, step_id: int, payload: schemas.PathCountedAttempt,
                                 current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..path_activity import choose_counted_attempt
    return choose_counted_attempt(db, current_user, path_id, step_id, payload.session_id)


@router.put("/user/paths/{path_id}/steps/{step_id}/attempts/{session_id}/draft")
async def save_activity_draft(path_id: int, step_id: int, session_id: str, payload: schemas.PathActivityDraft,
                              current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..path_activity import save_draft
    return save_draft(db, current_user, path_id, step_id, session_id, payload.revision,
                      payload.model_dump(exclude={"revision"}))


@router.post("/user/paths/{path_id}/steps/{step_id}/launch")
async def launch_step(path_id: int, step_id: int, current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    path, step, descriptor = require_step_launch(db, current_user, path_id, step_id)
    if step.step_type in ("tool", "guided_chat"):
        return {"step_type":step.step_type, "start_href":descriptor["start_href"]}
    if step.step_type == "guided_results_chat":
        return {"step_type":step.step_type, "path_id":path.id, "step_id":step.id,
                "results_step_id":step.results_step_id, "start_href":descriptor["start_href"]}
    if step.step_type == "assignment":
        # Opening the assignment is not evidence: only its explicit submission is.
        return {"step_type":step.step_type, "path_id":path.id, "step_id":step.id,
                "assignment_id":step.assignment_id, "start_href":descriptor["start_href"]}
    if step.step_type == "forum":
        # Opening the discussion is not evidence: only a published reply there is.
        return {"step_type":step.step_type, "path_id":path.id, "step_id":step.id,
                "topic_id":step.topic_id, "group_id":path.group_id, "start_href":descriptor["start_href"]}
    from ..questionnaire_sources import external_questionnaire_href
    from ..questionnaire_entry import latest_guided_entry
    plan, institution = administration_target(db, path.group_id, step.administration_plan_id)
    # The external password is a class access code: only members of the class
    # reach this endpoint, and it is shown only for the external delivery.
    display_password = (
        institution_password.reveal(institution.encrypted_password)
        if plan.delivery_mode == "external_it"
        else None
    )
    if plan.instrument_code in ("QPCS", "QPCC"):
        from .. import qpcs, qpcc
        FACTORS = (qpcs if plan.instrument_code == "QPCS" else qpcc).FACTORS
        score_factors = [{"code": factor["code"], "label_i18n": factor["labels"],
                          "label_it": factor["labels"]["it"], "label_en": factor["labels"]["en"]}
                         for factor in FACTORS]
    else:
        score_factors = [{"code": factor.code, "label_i18n": factor.label_i18n or {},
                          "label_it": factor.label_it, "label_en": factor.label_en}
                         for factor in db.query(models.Factor).filter_by(instrument_code=plan.instrument_code)
                         .order_by(models.Factor.sort_order, models.Factor.id)]
    return {"step_type":step.step_type, "path_id":path.id, "step_id":step.id, "administration_plan_id":plan.id,
            "latest_entry": latest_guided_entry(db, step, current_user["username"]),
            "instrument_code":plan.instrument_code, "locale":plan.locale, "delivery_mode":plan.delivery_mode,
            "external_href":external_questionnaire_href(plan.instrument_code) if plan.delivery_mode == "external_it" else None,
            "score_factors": score_factors,
            "institution":{"id":institution.id, "name":institution.name, "institution_code":institution.institution_code,
                           "institution_password":display_password}}


@router.post("/user/paths/{path_id}/steps/{step_id}/guided-entry")
async def guided_entry(path_id: int, step_id: int, payload: schemas.AdministrationGuidedEntryInput,
                       current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..questionnaire_entry import accept_guided_entry
    return accept_guided_entry(db, current_user, path_id, step_id, payload)


@router.post("/user/paths/{path_id}/steps/{step_id}/score")
async def score_step(path_id: int, step_id: int, payload: schemas.AdministrationRunnerInput,
                     current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..questionnaire_entry import score_in_app_step
    return score_in_app_step(db, current_user, path_id, step_id, payload)


@router.get("/user/paths/{path_id}/steps/{step_id}/deep-dive")
async def get_deep_dive_options(path_id: int, step_id: int,
                               current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..results_deep_dive import deep_dive_options
    return deep_dive_options(db, current_user, path_id, step_id)


@router.post("/user/paths/{path_id}/steps/{step_id}/deep-dive")
async def start_deep_dive(path_id: int, step_id: int, payload: Optional[schemas.ResultsChatStartInput] = None,
                          current_user=Depends(auth.get_current_user), db: Session=Depends(get_db)):
    from ..results_deep_dive import start_results_deep_dive
    return start_results_deep_dive(db, current_user, path_id, step_id,
                                   payload.result_id if payload else None,
                                   str(payload.attempt_id) if payload and payload.attempt_id else None)
