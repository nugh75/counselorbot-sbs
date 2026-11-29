"""Which classes a staff identity may manage: owned or shared with them.

Kept apart from the class routes so the forum boundary can scope staff
classes without importing the class-management router and its dependencies.

Tutor shares are read-only: they count only on GET/HEAD. The current request
method comes from a contextvar set by ``RequestMethodMiddleware``; outside a
request (job, CLI, direct helper call) tutor shares never count (fail-closed).
"""
from typing import Optional

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from . import models
from .request_context import is_read_only_request

CO_TEACHER = "co_teacher"
TUTOR = "tutor"


def _username(identity) -> Optional[str]:
    value = (identity.get("username") if isinstance(identity, dict) else getattr(identity, "username", "")) or ""
    return str(value).strip() or None


def _is_admin(identity) -> bool:
    return bool(identity.get("is_admin") if isinstance(identity, dict) else getattr(identity, "is_admin", False))


def share_visibility_condition():
    """SQL condition on GroupShare: tutors count only for read-only requests."""
    if is_read_only_request():
        return models.GroupShare.role.in_((CO_TEACHER, TUTOR))
    return models.GroupShare.role == CO_TEACHER


def user_share_condition(username: str):
    return and_(
        models.GroupShare.shared_with_username == (username or "").lower(),
        share_visibility_condition(),
    )


def has_group_share(db: Session, group_id: int, username: Optional[str]) -> bool:
    """True if `username` holds a share of `group_id` that counts for this request."""
    return db.query(models.GroupShare.id).filter(
        models.GroupShare.group_id == group_id,
        user_share_condition(username),
    ).first() is not None


def group_role(db: Session, identity, group: models.StudentGroup) -> Optional[str]:
    """Role of the identity in the class (owner | co_teacher | tutor), unfiltered by method."""
    if _is_admin(identity):
        return "owner"
    username = _username(identity)
    if not username:
        return None
    if group.owner_username == username:
        return "owner"
    row = db.query(models.GroupShare.role).filter(
        models.GroupShare.group_id == group.id,
        models.GroupShare.shared_with_username == username.lower(),
    ).first()
    if row is None:
        return None
    return row[0] or CO_TEACHER


def _visible_group_query(db: Session, identity):
    if _is_admin(identity):
        return db.query(models.StudentGroup)
    return owned_or_shared_group_query(db, identity)


def owned_or_shared_group_query(db: Session, identity):
    """Classi proprie o condivise, anche per l'amministratore: sono le sole
    che entrano nel contesto docente (teacher_context.visible_group_for_teacher)."""
    query = db.query(models.StudentGroup)
    username = _username(identity)
    # Proprietario o condivisa (shared_with_username e' salvato lowercase).
    shared_ids = db.query(models.GroupShare.group_id).filter(user_share_condition(username))
    return query.filter(
        or_(
            models.StudentGroup.owner_username == username,
            models.StudentGroup.id.in_(shared_ids),
        )
    )
