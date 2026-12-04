"""Deterministic, read-only resume overview for «Primi passi / Riprendi il filo».

The same calculation feeds the dynamic tool name, the cards at the top of the
page and the compact context handed to the orientation chat. Only the current
student's own rows and the classes they belong to are read. TeacherNote (the
teacher's private notes) and every other student's data are never touched.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from . import models

MAX_ITEMS = 24


def _iso(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _member_group_ids(db: Session, username: str) -> list[int]:
    rows = (
        db.query(models.GroupMembership.group_id)
        .join(models.StudentGroup, models.GroupMembership.group_id == models.StudentGroup.id)
        .filter(
            models.GroupMembership.username == username,
            models.StudentGroup.is_active.is_(True),
        )
        .all()
    )
    return [row[0] for row in rows]


def _item(kind: str, key, title: str, *, status: str = "open", due=None, href: str, detail: str = "") -> dict:
    return {
        "id": f"{kind}:{key}",
        "kind": kind,
        "title": title,
        "status": status,
        "due": _iso(due),
        "href": href,
        "detail": detail,
    }


def _frozen(db: Session, username: str) -> list[dict]:
    items = []
    for row in db.query(models.FrozenSession).filter_by(username=username).order_by(models.FrozenSession.updated_at.desc()):
        data = row.data or {}
        path_id, step_id = data.get("path_id"), data.get("path_step_id")
        if path_id and step_id:
            href = f"/profilo/piani-operativi/{int(path_id)}/{int(step_id)}?attempt={row.session_id}"
        else:
            href = f"/?frozen={row.session_id}"
        items.append(_item(
            "chat", row.session_id, row.questionnaire_type or "chat",
            status="in_progress", due=row.updated_at, href=href,
        ))
    return items


def _idea(db: Session, username: str) -> list[dict]:
    latest: dict[str, models.IdeaMapRevision] = {}
    for row in db.query(models.IdeaMapRevision).filter_by(username=username).order_by(models.IdeaMapRevision.id):
        latest[row.session_id] = row
    items = []
    for session_id, row in latest.items():
        spec = row.spec if isinstance(row.spec, dict) else {}
        title = str(spec.get("title") or spec.get("idea") or "IDEA")
        items.append(_item(
            "idea", session_id, title, status="in_progress", due=row.created_at,
            href=f"/?session_id={session_id}&instrument=IDEA",
        ))
    return items


def _tavoli(db: Session, username: str) -> list[dict]:
    items = []
    for row in db.query(models.Tavolo).filter_by(username=username).order_by(models.Tavolo.updated_at.desc()):
        items.append(_item(
            "tavolo", row.id, row.title or "Tavolo",
            status="saved" if row.saved_at else "in_progress", due=row.updated_at,
            href=f"/tavolo/{row.id}",
        ))
    return items


def _assignments(db: Session, username: str, group_ids: list[int]) -> list[dict]:
    if not group_ids:
        return []
    individual = db.query(models.AssignmentRecipient.id).filter(
        models.AssignmentRecipient.assignment_id == models.TeacherAssignment.id,
        models.AssignmentRecipient.username == username,
    ).exists()
    rows = db.query(models.TeacherAssignment).filter(
        or_(models.TeacherAssignment.recipient_username.is_(None), individual),
        models.TeacherAssignment.revoked_at.is_(None),
        models.TeacherAssignment.group_id.in_(group_ids),
    ).order_by(models.TeacherAssignment.id.desc()).all()
    work = {w.assignment_id: w for w in db.query(models.AssignmentWork).filter_by(username=username)}
    items = []
    for row in rows:
        settings = db.get(models.AssignmentLearningSettings, row.id)
        done = bool(work.get(row.id) and work[row.id].submission)
        snapshot = row.snapshot if isinstance(row.snapshot, dict) else {}
        title = str(snapshot.get("title") or row.source_kind or "Assegnazione")
        items.append(_item(
            "assignment", row.id, title,
            status="submitted" if done else "todo", due=settings.due_date if settings else None,
            href="/profilo/assegnazioni",
        ))
    return items


def _class_path_steps(db: Session, username: str, group_ids: list[int]) -> list[dict]:
    if not group_ids:
        return []
    paths = db.query(models.ClassPath).filter(
        models.ClassPath.group_id.in_(group_ids),
        models.ClassPath.status == "published",
    ).all()
    if not paths:
        return []
    now = datetime.now(timezone.utc)
    path_by_id = {path.id: path for path in paths}
    steps = db.query(models.ClassPathStep).filter(
        models.ClassPathStep.path_id.in_(list(path_by_id)),
        models.ClassPathStep.removed_at.is_(None),
        or_(models.ClassPathStep.active_from.is_(None), models.ClassPathStep.active_from <= now),
    ).order_by(models.ClassPathStep.path_id, models.ClassPathStep.position).all()
    if not steps:
        return []
    marks: dict[int, str] = {}
    for row in db.query(models.ClassPathProgress).filter(
        models.ClassPathProgress.step_id.in_([step.id for step in steps]),
        models.ClassPathProgress.username == username,
    ).order_by(models.ClassPathProgress.id):
        marks[row.step_id] = row.state
    items = []
    for step in steps:
        if marks.get(step.id) == "done":
            continue
        path = path_by_id[step.path_id]
        kind = "administration" if step.step_type == "questionnaire_administration" else "class_path"
        items.append(_item(
            kind, step.id, step.title or path.title,
            status="todo", due=step.due_date,
            href=f"/profilo/piani-operativi/{path.id}/{step.id}",
            detail=path.title,
        ))
    return items


def _meetings(db: Session, username: str, group_ids: list[int]) -> list[dict]:
    if not group_ids:
        return []
    now = datetime.now(timezone.utc)
    meeting_ids = set()
    for row in db.query(models.ClassMeeting).filter(models.ClassMeeting.group_id.in_(group_ids)):
        meeting_ids.add(row.id)
    meeting_ids.update(
        row.meeting_id for row in db.query(models.ClassMeetingGroup).filter(
            models.ClassMeetingGroup.group_id.in_(group_ids)
        )
    )
    if not meeting_ids:
        return []
    meetings = db.query(models.ClassMeeting).filter(
        models.ClassMeeting.id.in_(meeting_ids),
        models.ClassMeeting.status == "scheduled",
    ).all()
    bookings = {row.meeting_id: row for row in db.query(models.ClassMeetingBooking).filter_by(
        username=username, status="active"
    )}
    items = []
    for meeting in meetings:
        if meeting.kind == "group":
            if meeting.starts_at is None or meeting.starts_at < now:
                continue
            status, due = "booked", meeting.starts_at
        else:
            booking = bookings.get(meeting.id)
            if booking:
                slot = db.get(models.ClassMeetingSlot, booking.slot_id)
                due = slot.starts_at if slot else meeting.starts_at
                if due and due < now:
                    continue
                status = "booked"
            else:
                open_slot = db.query(models.ClassMeetingSlot).filter(
                    models.ClassMeetingSlot.meeting_id == meeting.id,
                    models.ClassMeetingSlot.status == "open",
                    models.ClassMeetingSlot.starts_at >= now,
                ).first()
                if open_slot is None:
                    continue
                status, due = "to_book", open_slot.starts_at
        items.append(_item(
            "meeting", meeting.id, meeting.title, status=status, due=due,
            href="/profilo",
        ))
    return items


def _timeline(db: Session, username: str) -> list[dict]:
    row = db.query(models.Log).filter_by(
        username=username, action="personal_timeline_workspace",
    ).order_by(models.Log.id.desc()).first()
    if row is None:
        return []
    workspace = (row.details or {}).get("workspace") or {}
    events = (workspace.get("timeline") or {}).get("events") or []
    today = _today()
    items = []
    for event in events:
        if not isinstance(event, dict) or event.get("tense") != "future":
            continue
        start = event.get("start_date") or event.get("end_date")
        if not start:
            continue
        try:
            if date.fromisoformat(str(start)[:10]) < today:
                continue
        except ValueError:
            continue
        items.append(_item(
            "timeline", event.get("id") or start, str(event.get("title") or "Linea del tempo"),
            status="planned", due=start, href="/profilo/timeline",
        ))
    return items


def _goal_reviews(db: Session, username: str) -> list[dict]:
    today = _today().isoformat()
    rows = db.query(models.PersonalGoal).filter(
        models.PersonalGoal.username == username,
        models.PersonalGoal.status == "active",
        models.PersonalGoal.review_date.isnot(None),
    ).all()
    items = []
    for row in rows:
        review = str(row.review_date or "")
        if not review or review[:10] > today:
            continue
        items.append(_item(
            "goal_review", row.id, row.title, status="due", due=review,
            href="/profilo/obiettivi",
        ))
    return items


def _forum_unread(db: Session, username: str, group_ids: list[int]) -> list[dict]:
    if not group_ids:
        return []
    authored = db.query(models.ForumPost.topic_id).filter(
        models.ForumPost.author_username == username,
        models.ForumPost.deleted_at.is_(None),
    ).subquery()
    topics = db.query(models.ForumTopic).filter(
        models.ForumTopic.group_id.in_(group_ids),
        models.ForumTopic.status == "published",
        models.ForumTopic.hidden_at.is_(None),
        or_(models.ForumTopic.author_username == username,
            models.ForumTopic.id.in_(db.query(authored.c.topic_id))),
    ).all()
    items = []
    for topic in topics:
        last_read = db.get(models.ForumRead, {"topic_id": topic.id, "username": username})
        latest = db.query(func.max(models.ForumPost.created_at)).filter(
            models.ForumPost.topic_id == topic.id,
            models.ForumPost.author_username != username,
            models.ForumPost.status == "published",
            models.ForumPost.hidden_at.is_(None),
            models.ForumPost.deleted_at.is_(None),
        ).scalar()
        if latest is None:
            continue
        if last_read is None or (last_read.last_read_at and latest > last_read.last_read_at):
            items.append(_item(
                "forum", topic.id, topic.title, status="unread", due=latest,
                href="/profilo/forum",
            ))
    return items


def _has_completed_activity(db: Session, username: str, group_ids: list[int]) -> bool:
    checks = (
        db.query(models.QuestionnaireResult.id).filter(models.QuestionnaireResult.username == username).first(),
        db.query(models.ResultReading.id).filter(models.ResultReading.username == username).first(),
        db.query(models.LearnerProfileRevision.id).filter(
            models.LearnerProfileRevision.username == username,
            models.LearnerProfileRevision.source != "orientation",
        ).first(),
        db.query(models.PortfolioItem.id).filter(models.PortfolioItem.username == username).first(),
        db.query(models.PersonalGoal.id).filter(models.PersonalGoal.username == username).first(),
        db.query(models.PersonalStrategy.id).filter(models.PersonalStrategy.username == username).first(),
        db.query(models.PqblSession.id).filter(models.PqblSession.username == username).first(),
        db.query(models.IdeaMapRevision.id).filter(models.IdeaMapRevision.username == username).first(),
        db.query(models.Tavolo.id).filter(models.Tavolo.username == username).first(),
        db.query(models.FrozenSession.id).filter(models.FrozenSession.username == username).first(),
        db.query(models.AssignmentWork.id).filter(models.AssignmentWork.username == username).first(),
        db.query(models.ClassMeetingBooking.id).filter(models.ClassMeetingBooking.username == username).first(),
        db.query(models.ClassMeetingAttendance.id).filter(models.ClassMeetingAttendance.username == username).first(),
        db.query(models.MemorySessionOwner.session_id).filter(models.MemorySessionOwner.username == username).first(),
        db.query(models.Log.id).filter(
            models.Log.username == username,
            models.Log.action.in_(["chat_message", "opencode_chat", "site_chat",
                                   "visual_workspace", "personal_timeline_workspace"]),
        ).first(),
        db.query(models.ForumPost.id).filter(models.ForumPost.author_username == username).first(),
        db.query(models.ForumTopic.id).filter(models.ForumTopic.author_username == username).first(),
    )
    if any(checks):
        return True
    if group_ids:
        if db.query(models.ClassPathProgress.id).filter(
            models.ClassPathProgress.username == username,
        ).first():
            return True
    return False


def build_resume(db: Session, username: str) -> dict:
    """Return ``{"started": bool, "items": [...]}`` for the current student."""
    username = str(username or "").strip()
    if not username:
        return {"started": False, "items": []}
    group_ids = _member_group_ids(db, username)
    items: list[dict] = []
    items += _frozen(db, username)
    items += _idea(db, username)
    items += _tavoli(db, username)
    items += _assignments(db, username, group_ids)
    items += _class_path_steps(db, username, group_ids)
    items += _meetings(db, username, group_ids)
    items += _timeline(db, username)
    items += _goal_reviews(db, username)
    items += _forum_unread(db, username, group_ids)

    seen: set[str] = set()
    unique = []
    for item in items:
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        unique.append(item)
    unique.sort(key=lambda row: (row["due"] is None, row["due"] or "", row["title"].lower()))
    unique = unique[:MAX_ITEMS]
    return {"started": bool(unique) or _has_completed_activity(db, username, group_ids), "items": unique}
