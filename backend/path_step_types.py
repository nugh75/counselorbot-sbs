"""Shared typed-step builder/availability/launch/completion boundary.

TF3 registers tool and Italian administration; TF4 adds in-app administrations
in other served locales; TF5 adds the optional guided deep dive on the result of
an earlier administration step; TF6 adds whole-class goal assignments, completed
by the student's explicit current submission; TF7 adds exact class discussions,
completed by the student's published reply, read through `forum_completion` as
identifiers, status and timestamps only. Later slices extend these branches
together with their strict input target and database constraint.
"""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import administration_context, forum_completion, models, scoring_service
from .class_access import class_enables
from .class_meetings import attendance, meeting_summary, meeting_target
from .class_path_completion import GUIDED_CHAT_COMPLETED, has_automatic_evidence

ADMINISTRATION_QUESTIONNAIRES = frozenset({"QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP"})


def delivery_unavailable(db: Session, plan) -> str | None:
    """Italian plans are external; other locales run in app only where served."""
    if plan.instrument_code not in ADMINISTRATION_QUESTIONNAIRES:
        return "administration_delivery_unavailable"
    if plan.delivery_mode == "external_it" and plan.locale == "it":
        return None
    if plan.delivery_mode == "in_app" and plan.locale != "it":
        # Never fall back to another locale: the exact plan locale must be served.
        if scoring_service.locale_available(db, plan.instrument_code, plan.locale):
            return None
        return "administration_locale_unavailable"
    return "administration_delivery_unavailable"


def administration_target(
    db: Session, group_id: int, plan_id: int, *, for_update=False
):
    plan_query = db.query(models.AdministrationPlan).filter_by(id=plan_id)
    if for_update:
        plan_query = plan_query.populate_existing().with_for_update()
    plan = plan_query.first()
    group = db.get(models.StudentGroup, group_id)
    if not plan or plan.group_id != group_id:
        raise HTTPException(422, "administration_class_mismatch")
    if (
        not group
        or not group.is_active
        or not group.institution_id
        or group.institution_id != plan.institution_id
    ):
        raise HTTPException(409, "administration_institution_mismatch")
    if reason := delivery_unavailable(db, plan):
        raise HTTPException(422, reason)
    if plan.status not in {"planned", "active"}:
        raise HTTPException(409, "administration_inactive")
    institution = administration_context.require_institution_backed(db, plan)
    instrument = (
        db.query(models.Instrument).filter_by(code=plan.instrument_code).first()
    )
    if (
        not instrument
        or not instrument.is_active
        or instrument.target_audience != "student"
    ):
        raise HTTPException(409, "tool_unavailable")
    if not class_enables(db.get(models.ClassSettings, group_id), plan.instrument_code):
        raise HTTPException(409, "tool_disabled_for_class")
    return plan, institution


ASSIGNMENT_TOOL_KEY = "assignments"


def assignment_target(db: Session, group_id: int, assignment_id: int, *, for_update=False):
    """Path v1 accepts only live whole-class goal assignments of the same class."""
    query = db.query(models.TeacherAssignment).filter_by(id=assignment_id)
    if for_update:
        query = query.populate_existing().with_for_update()
    assignment = query.first()
    if not assignment or assignment.group_id != group_id:
        raise HTTPException(422, "assignment_class_mismatch")
    if assignment.recipient_username is not None:
        raise HTTPException(422, "assignment_targeted")
    if assignment.source_kind != "goal":
        raise HTTPException(422, "assignment_not_goal")
    if assignment.revoked_at is not None:
        raise HTTPException(409, "assignment_revoked")
    group = db.get(models.StudentGroup, group_id)
    if not group or not group.is_active:
        raise HTTPException(409, "assignment_class_inactive")
    return assignment


def assignment_href(assignment_id):
    # The standalone assignment page opens this hash: one workflow, one submission.
    return f"/profilo/assegnazioni#assignment-{assignment_id}"


FORUM_TOOL_KEY = "forum"


def forum_target(db: Session, group_id: int, topic_id: int, *, for_update=False):
    """A published, visible discussion of this class, with the class forum on.

    The class's own forum setting decides, as on the forum routes: neither
    another class nor the student's tool view can open it.
    """
    row = forum_completion.topic(db, topic_id, for_update=for_update)
    if not row or row.group_id != group_id:
        raise HTTPException(422, "forum_topic_class_mismatch")
    if row.status != "published" or row.hidden_at is not None:
        raise HTTPException(409, "forum_topic_unavailable")
    group = db.get(models.StudentGroup, group_id)
    if not group or not group.is_active:
        raise HTTPException(409, "forum_class_inactive")
    if not class_enables(db.get(models.ClassSettings, group_id), FORUM_TOOL_KEY):
        raise HTTPException(409, "forum_disabled_for_class")
    return row


def forum_href(group_id, topic_id):
    return f"/profilo/classi/{group_id}/forum?topic={topic_id}"


def is_guided_chat_key(db, key):
    """A built-in guided path or an active student instrument that is not a questionnaire."""
    from .class_tools import builtin_guided_paths
    if key in builtin_guided_paths(db):
        return True
    if key in ADMINISTRATION_QUESTIONNAIRES:
        return False
    instrument = db.query(models.Instrument).filter_by(code=key).first()
    return bool(instrument and instrument.target_audience == "student" and instrument.tool_category != "assessment")


def is_tool_available_for_results(db, group_id, key):
    from .routes.class_paths import is_tool_available_for_class
    return key in ADMINISTRATION_QUESTIONNAIRES and is_tool_available_for_class(db, group_id, key)


def validate_step_input(db, path, value):
    from .routes.class_paths import get_class_enabled_tool_keys

    if value.step_type in ("tool", "guided_chat"):
        if value.tool_key not in get_class_enabled_tool_keys(db, path.group_id):
            raise HTTPException(
                422, f"Tool '{value.tool_key}' is not enabled for this class"
            )
        # A guided chat step names a chat, never a questionnaire or a personal tool.
        if value.step_type == "guided_chat" and not is_guided_chat_key(db, value.tool_key):
            raise HTTPException(422, "guided_chat_invalid")
    elif value.step_type == "guided_results_chat" and value.tool_key:
        if not is_tool_available_for_results(db, path.group_id, value.tool_key):
            raise HTTPException(422, "tool_unavailable")
    elif value.step_type == "questionnaire_administration":
        administration_target(db, path.group_id, value.administration_plan_id)
    elif value.step_type == "assignment":
        # Lock the row so a concurrent revocation is seen before this save commits.
        assignment_target(db, path.group_id, value.assignment_id, for_update=True)
    elif value.step_type == "forum":
        # Lock the discussion so a concurrent hide is seen before this save commits.
        forum_target(db, path.group_id, value.topic_id, for_update=True)
    elif value.step_type == "meeting":
        # Lock the meeting so a concurrent cancellation is seen before this save commits.
        meeting_target(db, path.group_id, value.meeting_id, for_update=True)
    elif value.step_type == "pending":
        # Only kept, never created here: pending steps come from applying a template.
        stored = db.query(models.ClassPathStep).filter_by(id=value.id, path_id=path.id).first()
        if not stored or stored.step_type != "pending":
            raise HTTPException(422, "pending_step_invalid")


def validate_composition(db, path, steps):
    """An analysis uses questionnaire data from this path, at most once;
    an assignment or a discussion is a target of at most one step of the path."""
    positions = {value.id: index for index, value in enumerate(steps) if value.id}
    assignments = [value.assignment_id for value in steps if value.step_type == "assignment"]
    if len(assignments) != len(set(assignments)):
        raise HTTPException(422, "duplicate_assignment_step")
    topics = [value.topic_id for value in steps if value.step_type == "forum"]
    if len(topics) != len(set(topics)):
        raise HTTPException(422, "duplicate_forum_step")
    meetings = [value.meeting_id for value in steps if value.step_type == "meeting"]
    if len(meetings) != len(set(meetings)):
        raise HTTPException(422, "duplicate_meeting_step")
    linked = set()
    for index, value in enumerate(steps):
        if value.step_type == "pending":
            config = db.get(models.ClassPathStep, value.id).pending_config or {}
            if config.get("kind") != "guided_results_chat" or config.get("tool_key"):
                continue
            source_id, source_index = config.get("results_step_id"), None
        elif value.step_type == "guided_results_chat" and not value.tool_key:
            source_id, source_index = value.results_step_id, value.results_from
        else:
            continue
        if source_index is None:
            stored = db.query(models.ClassPathStep).filter_by(id=source_id, path_id=path.id).first()
            if stored is None:
                raise HTTPException(422, "results_step_invalid")
            # A historical result source is data, not a prerequisite step.
            # Soft removal or visual reordering must not disable its analysis.
            if source_id not in positions:
                if stored.step_type != "questionnaire_administration" and not (stored.step_type == "pending"
                        and (stored.pending_config or {}).get("kind") == "questionnaire_administration"):
                    raise HTTPException(422, "results_step_invalid")
                continue
            source_index = positions[source_id]
        if source_index >= len(steps):
            raise HTTPException(422, "results_step_invalid")
        source = steps[source_index]
        if source.step_type == "pending":
            stored = db.get(models.ClassPathStep, source.id)
            questionnaire = (stored.pending_config or {}).get("kind") == "questionnaire_administration"
        else:
            questionnaire = source.step_type == "questionnaire_administration"
        if not questionnaire:
            raise HTTPException(422, "results_step_invalid")
        if source_index in linked:
            raise HTTPException(422, "duplicate_results_chat")
        linked.add(source_index)


def publication_problems(db, path, steps):
    """Every active step whose target, capability or reference blocks going live.

    Publication and restore share this report, so the teacher sees all the
    steps to fix at once instead of one error per attempt.
    """
    problems = []
    for step in steps:
        descriptor = step_descriptor(db, path, step)
        if step.step_type == "forum" and not (step.title or "").strip():
            problems.append({"step_id": step.id, "position": step.position,
                             "step_type": step.step_type, "reason": "forum_step_title_missing"})
        if not descriptor["available"]:
            problems.append({"step_id": step.id, "position": step.position,
                             "step_type": step.step_type, "reason": descriptor["availability_reason"]})
    return problems


def target_identity(value):
    if value.step_type == "pending":
        return value.step_type, value.id
    if value.step_type == "guided_results_chat":
        return value.step_type, value.results_step_id, value.tool_key or None
    target = {
        "tool": "tool_key",
        "guided_chat": "tool_key",
        "questionnaire_administration": "administration_plan_id",
        "guided_results_chat": "results_step_id",
        "assignment": "assignment_id",
        "forum": "topic_id",
        "meeting": "meeting_id",
    }[value.step_type]
    return value.step_type, getattr(value, target)


def apply_step_target(step, value):
    if step.active_from is not None and target_identity(step) != target_identity(value):
        raise HTTPException(409, "activated_step_target_immutable")
    if value.step_type == "pending":
        # validate_step_input already checked the stored step is still pending.
        return
    step.pending_config = None
    step.step_type = value.step_type
    step.tool_key = value.tool_key if value.step_type in ("tool", "guided_chat", "guided_results_chat") else None
    step.administration_plan_id = (
        value.administration_plan_id
        if value.step_type == "questionnaire_administration"
        else None
    )
    step.results_step_id = (
        value.results_step_id if value.step_type == "guided_results_chat" else None
    )
    step.assignment_id = value.assignment_id if value.step_type == "assignment" else None
    step.topic_id = value.topic_id if value.step_type == "forum" else None
    step.meeting_id = value.meeting_id if value.step_type == "meeting" else None


def results_step(db, step):
    """Historical administration data source, including a soft-removed step."""
    source = db.get(models.ClassPathStep, step.results_step_id) if step.results_step_id else None
    if (
        source
        and source.path_id == step.path_id
        and source.step_type == "questionnaire_administration"
    ):
        return source
    return None


def step_descriptor(db, path, step):
    from .routes.class_paths import (
        get_tool_start_href,
        is_auto_detect_tool,
        is_tool_available_for_class,
    )

    if step.step_type in ("tool", "guided_chat"):
        available = is_tool_available_for_class(db, path.group_id, step.tool_key)
        return {
            "available": available,
            "availability_reason": None if available else "tool_unavailable",
            "auto_detect": is_auto_detect_tool(db, step.tool_key),
            "target_summary": None,
            "start_href": get_tool_start_href(step.tool_key),
            "instrument_code": step.tool_key,
        }
    if step.step_type == "guided_results_chat" and step.tool_key:
        available = is_tool_available_for_results(db, path.group_id, step.tool_key)
        return {
            "available": available,
            "availability_reason": None if available else "tool_unavailable",
            "auto_detect": True,
            "target_summary": {"instrument_code": step.tool_key, "source": "personal"},
            "start_href": f"/profilo/piani-operativi/{path.id}/{step.id}/approfondimento",
            "instrument_code": step.tool_key,
        }
    if step.step_type == "assignment":
        return assignment_descriptor(db, path, step)
    if step.step_type == "forum":
        return forum_descriptor(db, path, step)
    if step.step_type == "meeting":
        return meeting_descriptor(db, path, step)
    if step.step_type == "pending":
        # Created at publication; until then the teacher sees what the template describes.
        return {
            "available": False,
            "availability_reason": "pending_preparation",
            "auto_detect": True,
            "target_summary": None,
            "start_href": None,
            "instrument_code": None,
        }
    deep_dive = step.step_type == "guided_results_chat"
    source = results_step(db, step) if deep_dive else step
    try:
        if source is None:
            raise HTTPException(409, "results_step_unavailable")
        plan, institute = administration_target(
            db, path.group_id, source.administration_plan_id
        )
    except HTTPException as error:
        return {
            "available": False,
            "availability_reason": error.detail,
            "auto_detect": True,
            "target_summary": None,
            "start_href": None,
            "instrument_code": None,
        }
    return {
        "available": True,
        "availability_reason": None,
        "auto_detect": True,
        "instrument_code": plan.instrument_code,
        "start_href": f"/profilo/piani-operativi/{path.id}/{step.id}"
        + ("/approfondimento" if deep_dive else ""),
        "target_summary": {
            "id": plan.id,
            "code": plan.code,
            "title": plan.title,
            "instrument_code": plan.instrument_code,
            "locale": plan.locale,
            "institution_name": institute.name,
            "delivery_mode": plan.delivery_mode,
            # The plan's own date, so a path step can derive its deadline.
            "scheduled_at": plan.scheduled_at.isoformat() if plan.scheduled_at else None,
            "location": plan.location,
            **({"results_step_id": source.id} if deep_dive else {}),
        },
    }


def assignment_descriptor(db, path, step):
    try:
        assignment = assignment_target(db, path.group_id, step.assignment_id)
    except HTTPException as error:
        return {
            "available": False,
            "availability_reason": error.detail,
            "auto_detect": True,
            "target_summary": None,
            "start_href": None,
            "instrument_code": ASSIGNMENT_TOOL_KEY,
        }
    settings = db.get(models.AssignmentLearningSettings, assignment.id)
    # Delivered snapshot only: later catalog edits or deletions never rewrite it.
    return {
        "available": True,
        "availability_reason": None,
        "auto_detect": True,
        "instrument_code": ASSIGNMENT_TOOL_KEY,
        "start_href": assignment_href(assignment.id),
        "target_summary": {
            "id": assignment.id,
            "title": assignment.snapshot.get("title", ""),
            "attachments": [
                {"kind": item.get("kind"), "title": item.get("title", "")}
                for item in assignment.attachments or []
            ],
            "intent": settings.intent if settings else "proposal",
            "due_date": settings.due_date.isoformat() if settings and settings.due_date else None,
        },
    }


def assignment_evidence(db, path, step, username):
    """The student's current explicit submission, made after the step's activation."""
    if step.active_from is None:
        return None
    try:
        assignment = assignment_target(db, path.group_id, step.assignment_id)
    except HTTPException:
        return None
    if not db.query(models.GroupMembership.id).filter_by(
        group_id=assignment.group_id, username=username
    ).first():
        return None
    work = (
        db.query(models.AssignmentWork)
        .filter_by(assignment_id=assignment.id, username=username)
        .first()
    )
    # Planning, private reflections and teacher feedback alone never count.
    if (
        work
        and work.submission is not None
        and work.submitted_at is not None
        and work.submitted_at >= step.active_from
    ):
        return {"kind": "assignment_submission", "at": work.submitted_at}
    return None


def forum_descriptor(db, path, step):
    try:
        row = forum_target(db, path.group_id, step.topic_id)
    except HTTPException as error:
        return {
            "available": False,
            "availability_reason": error.detail,
            "auto_detect": False,
            "target_summary": None,
            "start_href": None,
            "instrument_code": FORUM_TOOL_KEY,
        }
    # Identifiers and lock state only: the title and every message stay in the forum.
    return {
        "available": True,
        "availability_reason": None,
        "auto_detect": False,
        "instrument_code": FORUM_TOOL_KEY,
        "start_href": forum_href(path.group_id, row.id),
        "target_summary": {"id": row.id, "group_id": path.group_id, "locked": bool(row.locked)},
    }


def meeting_descriptor(db, path, step):
    """Date, place or link: the student sees them in the path; attendance completes the step."""
    try:
        row = meeting_target(db, path.group_id, step.meeting_id)
    except HTTPException as error:
        return {"available": False, "availability_reason": error.detail, "auto_detect": True,
                "target_summary": None, "start_href": None, "instrument_code": None}
    return {"available": True, "availability_reason": None, "auto_detect": True, "instrument_code": None,
            "start_href": None, "target_summary": meeting_summary(row)}


def forum_evidence(db, path, step, username):
    """The student's own published reply in that discussion, after activation."""
    if step.active_from is None or not db.query(models.GroupMembership.id).filter_by(
        group_id=path.group_id, username=username
    ).first():
        return None
    try:
        forum_target(db, path.group_id, step.topic_id)
    except HTTPException:
        return None
    at = forum_completion.first_published_reply_at(db, step.topic_id, username, step.active_from)
    return {"kind": "forum_reply", "at": at} if at else None


def forum_student_state(db, path, step, username):
    """Pending, hidden, locked and muted flags behind the student's next action."""
    return forum_completion.student_state(db, path.group_id, step.topic_id, username, step.active_from)


def completion_evidence(db, path, step, username):
    if step.step_type == "guided_chat":
        from .path_activity import activity_attempts
        completed = next((attempt for attempt in activity_attempts(db, step, username) if attempt["counted"]), None)
        return {"kind": "tool", "at": completed["started_at"]} if completed else None
    if step.step_type in ("tool", "guided_chat"):
        return (
            {"kind": "tool", "at": None}
            if has_automatic_evidence(db, step.tool_key, username, path.published_at)
            else None
        )
    if step.step_type == "guided_results_chat":
        from .path_activity import chosen_session
        chosen = chosen_session(db, step, username)
        return (chosen and deep_dive_evidence(db, step, username, session_id=chosen)) or deep_dive_evidence(db, step, username)
    if step.step_type == "assignment":
        return assignment_evidence(db, path, step, username)
    if step.step_type == "forum":
        return forum_evidence(db, path, step, username)
    if step.step_type == "meeting":
        mark = attendance(db, step.meeting_id, username)
        return {"kind": "meeting_attendance", "at": mark.marked_at} if mark else None
    # The attempt the student chose counts, otherwise the latest completed one.
    from .path_activity import chosen_session
    chosen = chosen_session(db, step, username)
    evidence = list(administration_evidence(db, step, username))
    return next((row for row in evidence if chosen and db.get(models.QuestionnaireResult, row["result_id"]).session_id == chosen),
                evidence[-1] if evidence else None)


def deep_dive_evidence(db, step, username, session_id=None):
    """Final guided-turn marker of a session bound to a still-qualifying result."""
    source = results_step(db, step)
    if step.active_from is None or (source is None and not step.tool_key):
        return None
    qualifying = {row["result_id"] for row in administration_evidence(db, source, username)} if source else None
    for binding in (
        db.query(models.ClassPathDeepDiveSession)
        .filter_by(step_id=step.id, username=username)
        .order_by(models.ClassPathDeepDiveSession.id.desc())  # latest completed counts by default
    ):
        if session_id is not None and binding.session_id != session_id:
            continue
        if binding.started_at < step.active_from or (qualifying is not None and binding.result_id not in qualifying):
            continue
        result = db.get(models.QuestionnaireResult, binding.result_id)
        if step.tool_key and not personal_result_qualifies(db, step, username, result):
            continue
        final_turn = (
            db.query(models.Log.timestamp)
            .filter(
                models.Log.action == GUIDED_CHAT_COMPLETED,
                models.Log.session_id == binding.session_id,
                models.Log.username == username,
                models.Log.questionnaire_type == result.questionnaire_type,
                models.Log.timestamp >= binding.started_at,
            )
            .order_by(models.Log.id)
            .first()
        )
        if final_turn:
            return {"kind": "guided_results_chat", "at": final_turn[0], "result_id": result.id}
    return None


def administration_evidence(db, step, username):
    """Yield each valid completion of an administration step, oldest first."""
    if step.active_from is None:
        return
    plan = db.get(models.AdministrationPlan, step.administration_plan_id)
    for evidence in (
        db.query(models.ClassPathStepEvidence)
        .filter_by(step_id=step.id, username=username, invalidated_at=None)
        .order_by(models.ClassPathStepEvidence.id)
    ):
        result = db.get(models.QuestionnaireResult, evidence.result_id)
        if (
            not result
            or not plan
            or result.username != username
            or result.administration_plan_id != plan.id
            or result.questionnaire_type != plan.instrument_code
            or result.locale != plan.locale
        ):
            continue
        if not valid_scores(db, result.questionnaire_type, result.scores):
            continue
        if evidence.kind == "guided_entry":
            entry = db.get(models.QuestionnaireGuidedEntry, evidence.guided_entry_id)
            if (
                entry
                and entry.username == username
                and entry.result_id == result.id
                and entry.step_id == step.id
                and entry.accepted_at >= step.active_from
                and evidence.recorded_at >= step.active_from
            ):
                yield {"kind": "guided_entry", "at": entry.accepted_at, "result_id": result.id}
        elif evidence.kind == "confirmed_import" and result.source == "imported":
            confirmation = db.get(
                models.QuestionnaireImportConfirmation, evidence.import_confirmation_id
            )
            if (
                confirmation
                and not confirmation.invalidated_at
                and confirmation.username == username
                and confirmation.result_id == result.id
                and confirmation.administration_plan_id == plan.id
                and confirmation.batch_id
                and confirmation.confirmed_by
                and confirmation.confirmed_at >= step.active_from
                and evidence.recorded_at >= step.active_from
            ):
                yield {
                    "kind": "confirmed_import",
                    "at": confirmation.confirmed_at,
                    "result_id": result.id,
                }


def personal_result_qualifies(db, step, username, result):
    return bool(result and result.username == username and result.questionnaire_type == step.tool_key
                and valid_scores(db, step.tool_key, result.scores))


def valid_scores(db, instrument_code, scores):
    if instrument_code in ("QPCS", "QPCC"):
        from . import qpcs, qpcc
        validate_scores = (qpcs if instrument_code == "QPCS" else qpcc).validate_scores
        try:
            validate_scores(scores)
            return True
        except ValueError:
            return False
    factors = {
        row.code
        for row in db.query(models.Factor).filter_by(instrument_code=instrument_code)
    }
    if instrument_code.upper() == "RIASEC":
        # RIASEC keeps the raw area totals (0-40) so the high-point code can be
        # recomputed from the stored result.
        return (
            bool(factors)
            and isinstance(scores, dict)
            and set(scores) == factors
            and all(type(value) is int and 0 <= value <= 40 for value in scores.values())
        )
    return (
        bool(factors)
        and isinstance(scores, dict)
        and set(scores) == factors
        and all(type(value) is int and 1 <= value <= 9 for value in scores.values())
    )
