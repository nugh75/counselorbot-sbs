"""Classi/gruppi di studenti: entita' autonoma del docente.

La classe esiste a prescindere dalle somministrazioni; lo studente entra con il
link di invito (web /gruppo?g=CODICE o deep link Telegram) oppure inserendo il
codice classe dal profilo. Un piano di somministrazione puo' agganciare la
classe (AdministrationPlan.group_id): i risultati degli studenti della classe
vengono taggati automaticamente col piano dello strumento corrispondente.
Note e messaggi del docente vivono qui, sulla classe.
"""
import glob
import os
import re
import secrets
import string
from datetime import UTC, datetime, timezone
from types import SimpleNamespace
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import auth, database, models, schemas
from ..class_access import FORUM_OPTIONS, active_view_group_ids, forum_option
from ..class_tools import ALWAYS_ON, tool_catalog
from ..db_compat import dialect_insert
from ..group_visibility import (
    CO_TEACHER,
    TUTOR,
    _is_admin,
    _username,
    _visible_group_query,
    group_role,
    has_group_share,
    owned_or_shared_group_query,
)
from ..institution_access import require_institution_teacher
from ..reading_audience import AUDIENCE_BANDS
from ..test_accounts import is_test_member, real_membership
from ..user_names import store_user_display_name

router = APIRouter()
get_db = database.get_db

CLASS_IMAGES_STORAGE_DIR = os.getenv(
    "CLASS_IMAGES_STORAGE_DIR",
    os.path.join(database.DATA_DIR, "class_images"),
)
MAX_CLASS_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

CLASS_PRESET_IMAGE_RE = re.compile(r"^/images/classes/[a-z0-9-]+\.svg$")


def _sniff_class_image(data: bytes) -> Optional[str]:
    """Return the file extension for PNG/JPEG/WebP/GIF magic bytes, else None."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    return None


def _valid_class_image_url(value: Optional[str], group_id: Optional[int] = None) -> Optional[str]:
    """Accept only empty, a preset path or the group's own upload URL; 422 otherwise."""
    url = (value or "").strip()
    if not url:
        return None
    if CLASS_PRESET_IMAGE_RE.fullmatch(url):
        return url
    if group_id is not None and re.fullmatch(rf"/api/groups/{group_id}/image\?v=\d+", url):
        return url
    raise HTTPException(status_code=422, detail="URL immagine non valido: usa un'immagine predefinita o carica un file.")


GROUP_CODE_RE = re.compile(r"^GR-[A-Z0-9][A-Z0-9-]{2,28}$")
CODE_ALPHABET = string.ascii_uppercase + string.digits


def _generate_code(db: Session) -> str:
    for _ in range(20):
        suffix = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        code = f"GR-{suffix}"
        if not db.query(models.StudentGroup).filter(models.StudentGroup.code == code).first():
            return code
    raise HTTPException(status_code=500, detail="Impossibile generare un codice classe univoco")


def _require_visible_group(db: Session, identity, group_id: int) -> models.StudentGroup:
    group = _visible_group_query(db, identity).filter(models.StudentGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Classe non trovata")
    return group


def _require_institution_membership(db: Session, identity, group: models.StudentGroup) -> None:
    """Isolate groups tied to an institution: require active teacher membership (or return 404).

    Il proprietario della classe vede sempre i propri iscritti, anche se non è
    (ancora) registrato come docente dell'istituto: evita che una classe con
    docenti iscritti come studenti risulti vuota per il docente proprietario.
    """
    username = identity.get("username") if isinstance(identity, dict) else getattr(identity, "username", None)
    is_owner = group.owner_username == username
    is_shared = False
    if not is_owner and username:
        is_shared = has_group_share(db, group.id, str(username))
    if group.institution_id is not None and not (is_owner or is_shared):
        from ..institution_access import require_institution_teacher
        try:
            require_institution_teacher(db, identity, group.institution_id)
        except HTTPException:
            raise HTTPException(status_code=404, detail="Classe non trovata")


def _members_count(db: Session, group_id: int) -> int:
    return db.query(models.GroupMembership).filter(models.GroupMembership.group_id == group_id, real_membership()).count()



def _valid_level(value) -> str | None:
    """Fascia della classe: serve a filtrare le letture certificate per eta'."""
    level = (value or "").strip() or None
    if level and level not in AUDIENCE_BANDS:
        raise HTTPException(status_code=400, detail=f"Fascia non valida: usa una fra {list(AUDIENCE_BANDS)}")
    return level


_MY_ROLE_UNSET = object()


def _serialize_groups(db: Session, groups: list[models.StudentGroup], identity=None) -> list[dict]:
    """Serialize many classes with a constant number of queries (counts via GROUP BY)."""
    ids = [group.id for group in groups]
    roles: dict[int, str] = {}
    own_username = _username(identity) if identity is not None else None
    identity_is_admin = identity is not None and _is_admin(identity)
    if ids and own_username and not identity_is_admin:
        roles = {
            group_id: (role or CO_TEACHER)
            for group_id, role in db.query(models.GroupShare.group_id, models.GroupShare.role).filter(
                models.GroupShare.group_id.in_(ids),
                models.GroupShare.shared_with_username == own_username.lower(),
            ).all()
        }
    members: dict[int, int] = {}
    shares: dict[int, int] = {}
    institutions: dict[int, str] = {}
    if ids:
        members = dict(
            db.query(models.GroupMembership.group_id, func.count())
            .filter(models.GroupMembership.group_id.in_(ids), real_membership())
            .group_by(models.GroupMembership.group_id)
            .all()
        )
        shares = dict(
            db.query(models.GroupShare.group_id, func.count())
            .filter(models.GroupShare.group_id.in_(ids))
            .group_by(models.GroupShare.group_id)
            .all()
        )
    inst_ids = {group.institution_id for group in groups if group.institution_id is not None}
    if inst_ids:
        institutions = dict(
            db.query(models.Institution.id, models.Institution.name)
            .filter(models.Institution.id.in_(inst_ids))
            .all()
        )
    return [
        _serialize_group(
            db, group,
            members_count=members.get(group.id, 0),
            shares_count=shares.get(group.id, 0),
            institution_name=institutions.get(group.institution_id),
            identity=identity,
            my_role=("owner" if identity_is_admin or
                     (own_username and group.owner_username == own_username)
                     else roles.get(group.id)),
        )
        for group in groups
    ]


def _serialize_group(db: Session, group: models.StudentGroup, *, members_count: int | None = None,
                     shares_count: int | None = None, institution_name: str | None = None,
                     identity=None, my_role=_MY_ROLE_UNSET) -> dict:
    if my_role is _MY_ROLE_UNSET:
        my_role = group_role(db, identity, group) if identity is not None else None
    if shares_count is None:
        shares_count = db.query(models.GroupShare).filter(models.GroupShare.group_id == group.id).count()
    if members_count is None:
        members_count = _members_count(db, group.id)
    if institution_name is None and group.institution_id:
        institution_name = db.get(models.Institution, group.institution_id).name
    return {
        "id": group.id,
        "code": group.code,
        "name": group.name,
        "school": group.school,
        "school_level": group.school_level,
        "institution_id": group.institution_id,
        "institution_name": institution_name,
        "description": group.description,
        "methodologies": group.methodologies,
        "context_visible_to_students": bool(group.context_visible_to_students),
        "image_url": group.image_url,
        "owner_username": group.owner_username,
        "is_active": group.is_active,
        "members_count": members_count,
        "shares_count": shares_count,
        "my_role": my_role,
        "created_at": group.created_at.isoformat() if group.created_at else None,
    }


def _serialize_note(note: models.TeacherNote) -> dict:
    return {
        "id": note.id,
        "group_id": note.group_id,
        "username": note.username,
        "author_username": note.author_username,
        "kind": note.kind,
        "text": note.text,
        "visible_to_student": note.visible_to_student,
        "telegram_delivered": note.telegram_delivered,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }


def ensure_membership(db: Session, group_id: int, username: str, joined_via: str) -> models.GroupMembership:
    """Iscrizione idempotente di uno studente a una classe.

    INSERT ... ON CONFLICT DO NOTHING sul vincolo (group_id, username): due
    ingressi concorrenti producono una sola riga e nessun errore.
    """
    db.execute(
        dialect_insert(db, models.GroupMembership.__table__)
        .values(group_id=group_id, username=username, joined_via=joined_via)
        .on_conflict_do_nothing(index_elements=["group_id", "username"])
    )
    membership = (
        db.query(models.GroupMembership)
        .filter(
            models.GroupMembership.group_id == group_id,
            models.GroupMembership.username == username,
        )
        .one()
    )
    from ..privacy.authz import sync_grants_for_membership
    sync_grants_for_membership(db, group_id, username, created_at=membership.created_at)
    return membership


def _require_group_member(db: Session, group: models.StudentGroup, username: str) -> None:
    member = (
        db.query(models.GroupMembership.id)
        .filter(
            models.GroupMembership.group_id == group.id,
            models.GroupMembership.username == username,
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Studente non trovato in questa classe")


# --- CRUD classi (docente/ricercatore/admin) ---------------------------------

def _require_settings_group(db: Session, identity, group_id: int, *, for_update=False):
    query = _visible_group_query(db, identity).filter(models.StudentGroup.id == group_id)
    if for_update:
        query = query.with_for_update()
    group = query.first()
    if not group:
        raise HTTPException(status_code=403, detail="Class settings access denied")
    return group


def _preset_summary(preset):
    """Name, provider and model of a counselor's preset; None means the installation default."""
    if preset is None:
        return None
    return {"name": preset.name, "provider": preset.provider, "model": preset.model}


def _serialize_settings(db: Session, group_id: int, settings) -> dict:
    presets = {row.id: row for row in db.query(models.ModelPreset).all()}
    disabled_tools = settings.disabled_tool_keys if settings else []
    disabled_counselors = settings.disabled_counselor_ids if settings else []
    result = {
        "group_id": group_id,
        "revision": settings.revision if settings else 1,
        "disabled_tool_keys": disabled_tools,
        "disabled_counselor_ids": disabled_counselors,
        "default_counselor_id": settings.default_counselor_id if settings else None,
        "tools": tool_catalog(db, disabled_tools),
        "counselors": [{"id": row.id, "name": row.name, "avatar_url": row.avatar_url,
                        "approach_categories": row.approach_categories or [],
                        # #205: what the counselor is and which institution model answers.
                        "description": row.description, "description_i18n": row.description_i18n or {},
                        "model": _preset_summary(presets.get(row.preset_id)),
                        "admin_enabled": bool(row.is_active),
                        "enabled": bool(row.is_active) and row.id not in disabled_counselors}
                       for row in db.query(models.Counselor).filter(
                           models.Counselor.owner_username.is_(None)
                       ).order_by(models.Counselor.sort_order, models.Counselor.id).all()],
        "forum": _serialize_forum_options(settings),
        "students_personal_ai": settings.students_personal_ai if settings else True,
        "response_format": settings.response_format if settings else None,
        "response_length": settings.response_length if settings else None,
        "response_reasoning": settings.response_reasoning if settings else None,
        "allow_student_response_format": settings.allow_student_response_format if settings else True,
        "allow_student_response_length": settings.allow_student_response_length if settings else True,
        "allow_student_response_reasoning": settings.allow_student_response_reasoning if settings else True,
    }
    latest = {}
    for row in db.query(models.ClassSettingsAuditLog).filter_by(group_id=group_id).order_by(models.ClassSettingsAuditLog.id.desc()):
        if row.action != "unlock":
            latest.setdefault((row.target_kind, row.target_id), row.actor_role == "admin")
    for kind, rows, column, id_key in (
        ("tool", result["tools"], "locked_tool_keys", "key"),
        ("counselor", result["counselors"], "locked_counselor_ids", "id"),
    ):
        locks = (getattr(settings, column) or {}) if settings else {}
        for row in rows:
            target = str(row[id_key])
            lock = locks.get(target)
            row.update(locked=bool(lock), locked_enabled=lock["enabled"] if lock else None,
                       locked_by=lock.get("locked_by") if lock else None,
                       locked_at=lock.get("locked_at") if lock else None,
                       changed_by_admin=latest.get((kind, target), False))
            if lock:
                row["enabled"] = row["admin_enabled"] and lock["enabled"]
    locks = settings.locked_forum_options or {} if settings else {}
    for key in ("students_can_open", "premoderation"):
        result["forum"][f"{key}_locked"] = key in locks
        result["forum"][f"{key}_lock"] = locks.get(key)
        result["forum"][f"{key}_changed_by_admin"] = latest.get(("forum_option", key), False)
    return result


def _audit_setting(db, group_id, identity, action, kind, target, old, new, reason=None):
    db.add(models.ClassSettingsAuditLog(
        group_id=group_id, actor_username=_username(identity),
        actor_display_name=identity.get("name") or _username(identity),
        actor_role="admin" if _is_admin(identity) else "teacher", action=action,
        target_kind=kind, target_id=str(target), old_value=old, new_value=new,
        reason=reason.strip() or None if reason else None,
    ))


def _locked_response(kind, target):
    return JSONResponse(status_code=422, content={"detail": "item_locked_by_admin",
                                                "item_kind": kind, "item_id": str(target)})


def _require_class_admin(identity):
    # The legacy active-admin dependency also admits researchers.
    if not _is_admin(identity):
        raise HTTPException(403, "Class administration requires an administrator")


@router.get("/admin/classes")
async def list_admin_classes(search: str = "", owner: str = "", institution_id: Optional[int] = None,
                             is_active: Optional[bool] = None,
                             current_user=Depends(auth.get_current_user), db: Session = Depends(get_db)):
    _require_class_admin(current_user)
    query = db.query(models.StudentGroup)
    if search.strip():
        needle = "%" + search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(or_(*(column.ilike(needle, escape="\\") for column in (
            models.StudentGroup.name, models.StudentGroup.code, models.StudentGroup.school))))
    if owner:
        query = query.filter(models.StudentGroup.owner_username == owner)
    if institution_id is not None:
        query = query.filter(models.StudentGroup.institution_id == institution_id)
    if is_active is not None:
        query = query.filter(models.StudentGroup.is_active == is_active)
    groups = query.order_by(models.StudentGroup.name, models.StudentGroup.id).all()
    ids = [group.id for group in groups]
    settings = {row.group_id: row for row in db.query(models.ClassSettings).filter(models.ClassSettings.group_id.in_(ids))}
    names = {row.username: row.display_name for row in db.query(models.UserDisplayName).filter(
        models.UserDisplayName.username.in_([group.owner_username for group in groups]))}
    institutions = {row.id: row.name for row in db.query(models.Institution).filter(
        models.Institution.id.in_([group.institution_id for group in groups if group.institution_id]))}
    shares = {}
    for row in db.query(models.GroupShare).filter(models.GroupShare.group_id.in_(ids)).order_by(models.GroupShare.shared_with_username):
        shares.setdefault(row.group_id, []).append(row.shared_with_username)
    counts = dict(db.query(models.GroupMembership.group_id, func.count(models.GroupMembership.id)).filter(
        models.GroupMembership.group_id.in_(ids), real_membership()).group_by(models.GroupMembership.group_id).all())
    result = []
    for group in groups:
        row = settings.get(group.id)
        result.append({"id": group.id, "name": group.name, "code": group.code, "school": group.school,
                       "school_level": group.school_level, "institution_id": group.institution_id,
                       "institution_name": institutions.get(group.institution_id),
                       "owner_username": group.owner_username, "owner_display_name": names.get(group.owner_username),
                       "co_teachers": shares.get(group.id, []), "members_count": counts.get(group.id, 0),
                       "is_active": group.is_active, "created_at": group.created_at,
                       "has_custom_settings": bool(row and (row.disabled_tool_keys or row.disabled_counselor_ids
                            or row.default_counselor_id or row.forum_students_can_open or row.forum_premoderation
                            or row.students_personal_ai is False)),
                       "locked_items_count": sum(len(getattr(row, column) or {}) for column in (
                           "locked_tool_keys", "locked_counselor_ids", "locked_forum_options")) if row else 0})
    return result


@router.get("/teacher/groups/{group_id}/settings/audit-log")
async def class_settings_audit_log(group_id: int, current_user=Depends(auth.get_current_plan_manager),
                                  db: Session = Depends(get_db)):
    _require_settings_group(db, current_user, group_id)
    return [{key: getattr(row, key) for key in ("id", "actor_username", "actor_display_name", "actor_role",
             "action", "target_kind", "target_id", "old_value", "new_value", "reason", "created_at")}
            for row in db.query(models.ClassSettingsAuditLog).filter_by(group_id=group_id)
            .order_by(models.ClassSettingsAuditLog.id.desc()).all()]


def _lock_target(db, payload):
    if payload.target_kind == "tool":
        row = next((row for row in tool_catalog(db, []) if row["key"] == payload.target_id and not row["always_on"]), None)
        if row:
            return "locked_tool_keys", "enabled", row["admin_enabled"]
    elif payload.target_kind == "counselor":
        if payload.target_id.isascii() and payload.target_id.isdecimal() and str(int(payload.target_id)) == payload.target_id and 0 < int(payload.target_id) <= 2147483647:
            row = db.query(models.Counselor).filter_by(id=int(payload.target_id), owner_username=None).first()
            if row:
                return "locked_counselor_ids", "enabled", bool(row.is_active)
    elif payload.target_id in {"students_can_open", "premoderation"}:
        return "locked_forum_options", "value", True
    raise HTTPException(422, "Unknown or non-editable lock target")


def _item_state(settings, kind, target):
    if kind == "tool":
        return target not in (settings.disabled_tool_keys or [])
    if kind == "counselor":
        return int(target) not in (settings.disabled_counselor_ids or [])
    return bool(getattr(settings, "forum_" + target))


@router.post("/admin/groups/{group_id}/settings/lock")
async def lock_class_setting(group_id: int, payload: schemas.ClassSettingsLock,
                             current_user=Depends(auth.get_current_user), db: Session = Depends(get_db)):
    _require_class_admin(current_user)
    _require_settings_group(db, current_user, group_id, for_update=True)
    column, value_key, platform_enabled = _lock_target(db, payload)
    if payload.state and not platform_enabled:
        raise HTTPException(422, "cannot_lock_on_platform_disabled")
    settings = db.get(models.ClassSettings, group_id, populate_existing=True)
    if settings is None:
        settings = models.ClassSettings(group_id=group_id, revision=1, updated_by=_username(current_user))
        db.add(settings)
        db.flush()
    locks = dict(getattr(settings, column) or {})
    old = {value_key: _item_state(settings, payload.target_kind, payload.target_id), "locked": payload.target_id in locks}
    now = datetime.now(UTC).isoformat()
    locks[payload.target_id] = {value_key: payload.state, "locked_by": _username(current_user), "locked_at": now}
    setattr(settings, column, locks)
    if payload.target_kind in {"tool", "counselor"}:
        deny_column = "disabled_tool_keys" if payload.target_kind == "tool" else "disabled_counselor_ids"
        target = payload.target_id if payload.target_kind == "tool" else int(payload.target_id)
        disabled = set(getattr(settings, deny_column) or [])
        disabled.discard(target) if payload.state else disabled.add(target)
        setattr(settings, deny_column, sorted(disabled))
        if payload.target_kind == "counselor" and not payload.state and settings.default_counselor_id == target:
            _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "default_counselor_id",
                           target, None, payload.reason)
            settings.default_counselor_id = None
    else:
        setattr(settings, "forum_" + payload.target_id, payload.state)
    _audit_setting(db, group_id, current_user, "lock", payload.target_kind, payload.target_id,
                   old, {value_key: payload.state, "locked": True}, payload.reason)
    settings.revision += 1
    settings.updated_by = _username(current_user)
    db.commit()
    return {"status": "locked", "target_kind": payload.target_kind, "target_id": payload.target_id,
            "state": payload.state, "locked_by": _username(current_user), "locked_at": now}


@router.post("/admin/groups/{group_id}/settings/unlock")
async def unlock_class_setting(group_id: int, payload: schemas.ClassSettingsLockTarget,
                               current_user=Depends(auth.get_current_user), db: Session = Depends(get_db)):
    _require_class_admin(current_user)
    _require_settings_group(db, current_user, group_id, for_update=True)
    column, value_key, _ = _lock_target(db, payload)
    settings = db.get(models.ClassSettings, group_id, populate_existing=True)
    locks = dict(getattr(settings, column) or {}) if settings else {}
    if payload.target_id not in locks:
        raise HTTPException(404, "Class settings lock not found")
    old = locks.pop(payload.target_id)
    setattr(settings, column, locks)
    _audit_setting(db, group_id, current_user, "unlock", payload.target_kind, payload.target_id,
                   {value_key: old[value_key], "locked": True}, {value_key: old[value_key], "locked": False}, payload.reason)
    settings.revision += 1
    settings.updated_by = _username(current_user)
    db.commit()
    return {"status": "unlocked", "target_kind": payload.target_kind, "target_id": payload.target_id}


def _serialize_forum_options(settings) -> dict:
    result = {}
    for name in FORUM_OPTIONS:
        result[name], result[f"{name}_locked"] = forum_option(settings, name)
    return result


def _forum_settings_log(previous, settings, previous_tools) -> list[str]:
    """Readable `option: on|off` lines for the forum moderation log (ids and names only)."""
    changes = [f"{name}: {'on' if forum_option(settings, name)[0] else 'off'}" for name in FORUM_OPTIONS
               if forum_option(previous, name)[0] != forum_option(settings, name)[0]]
    if ("forum" in previous_tools) != ("forum" in settings.disabled_tool_keys):
        changes.insert(0, f"forum: {'off' if 'forum' in settings.disabled_tool_keys else 'on'}")
    return changes


@router.get("/student/class-chat-settings")
async def get_student_class_chat_settings(
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    username = current_user.get("username") or current_user.get("sub")
    if not username:
        return {"group_ids": [], "allow_student_response_format": True,
                "allow_student_response_length": True, "allow_student_response_reasoning": True,
                "response_format": None, "response_length": None, "response_reasoning": None}
    group_ids = active_view_group_ids(db, current_user)
    if not group_ids:
        return {"group_ids": [], "allow_student_response_format": True,
                "allow_student_response_length": True, "allow_student_response_reasoning": True,
                "response_format": None, "response_length": None, "response_reasoning": None}
    rows = db.query(models.ClassSettings).filter(models.ClassSettings.group_id.in_(group_ids)).all()
    if not rows:
        return {"group_ids": group_ids, "allow_student_response_format": True,
                "allow_student_response_length": True, "allow_student_response_reasoning": True,
                "response_format": None, "response_length": None, "response_reasoning": None}
    return {
        "group_ids": group_ids,
        "allow_student_response_format": all(getattr(r, "allow_student_response_format", True) for r in rows),
        "allow_student_response_length": all(getattr(r, "allow_student_response_length", True) for r in rows),
        "allow_student_response_reasoning": all(getattr(r, "allow_student_response_reasoning", True) for r in rows),
        "response_format": next((r.response_format for r in rows if getattr(r, "response_format", None)), None),
        "response_length": next((r.response_length for r in rows if getattr(r, "response_length", None)), None),
        "response_reasoning": next((r.response_reasoning for r in rows if getattr(r, "response_reasoning", None)), None),
    }


@router.get("/teacher/groups/{group_id}/settings")
async def get_class_settings(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    _require_settings_group(db, current_user, group_id)
    return _serialize_settings(db, group_id, db.get(models.ClassSettings, group_id))


@router.put("/teacher/groups/{group_id}/settings")
async def put_class_settings(
    group_id: int,
    payload: schemas.ClassSettingsUpdate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    # Lock the parent even before the first settings row exists. Concurrent first
    # saves serialize here, so one wins and the other gets the usual 409.
    _require_settings_group(db, current_user, group_id, for_update=True)
    settings = db.get(models.ClassSettings, group_id, populate_existing=True)
    if payload.revision != (settings.revision if settings else 1):
        raise HTTPException(status_code=409, detail="Class settings revision mismatch")
    catalog = tool_catalog(db, [])
    allowed = {row["key"] for row in catalog if not row["always_on"]} - ALWAYS_ON
    if set(payload.disabled_tool_keys) - allowed:
        raise HTTPException(status_code=422, detail="Unknown or always-on tool key")
    institutional = {row.id: row for row in db.query(models.Counselor).filter(
        models.Counselor.owner_username.is_(None)
    ).all()}
    disabled_counselors = payload.disabled_counselor_ids
    if disabled_counselors is None:
        disabled_counselors = settings.disabled_counselor_ids if settings else []
    if set(disabled_counselors) - institutional.keys():
        raise HTTPException(status_code=422, detail="Unknown or private counselor")
    for kind, locks, disabled in (
        ("tool", settings.locked_tool_keys if settings else {}, set(payload.disabled_tool_keys)),
        ("counselor", settings.locked_counselor_ids if settings else {}, {str(id) for id in disabled_counselors}),
    ):
        for target, lock in (locks or {}).items():
            if lock["enabled"] != (target not in disabled):
                return _locked_response(kind, target)
    if payload.forum is not None:
        for target, lock in ((settings.locked_forum_options or {}) if settings else {}).items():
            if target in FORUM_OPTIONS and lock["value"] != getattr(payload.forum, target):
                return _locked_response("forum_option", target)
    default_id = (payload.default_counselor_id if "default_counselor_id" in payload.model_fields_set
                  else settings.default_counselor_id if settings else None)
    if default_id is not None and (default_id not in institutional or default_id in disabled_counselors
                                   or not institutional[default_id].is_active):
        raise HTTPException(status_code=422, detail="Default counselor must be enabled and institutional")
    previous = (SimpleNamespace(forum_students_can_open=settings.forum_students_can_open,
                                forum_premoderation=settings.forum_premoderation,
                                locked_forum_options=settings.locked_forum_options) if settings else None)
    previous_tools = list(settings.disabled_tool_keys or []) if settings else []
    if settings is None:
        settings = models.ClassSettings(group_id=group_id, revision=1, updated_by=_username(current_user))
        db.add(settings)
        db.flush()
    for kind, old_disabled, new_disabled in (
        ("tool", set(settings.disabled_tool_keys or []), set(payload.disabled_tool_keys)),
        ("counselor", set(settings.disabled_counselor_ids or []), set(disabled_counselors)),
    ):
        for target in sorted(old_disabled ^ new_disabled):
            _audit_setting(db, group_id, current_user, "setting_change", kind, target,
                           {"enabled": target not in old_disabled}, {"enabled": target not in new_disabled}, payload.reason)
    if default_id != settings.default_counselor_id:
        _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "default_counselor_id",
                       settings.default_counselor_id, default_id, payload.reason)
    if payload.forum is not None:
        for name in FORUM_OPTIONS:
            old, new = bool(getattr(settings, f"forum_{name}")), getattr(payload.forum, name)
            if old != new:
                _audit_setting(db, group_id, current_user, "setting_change", "forum_option", name,
                               {"value": old}, {"value": new}, payload.reason)
                setattr(settings, f"forum_{name}", new)
    if payload.students_personal_ai is not None and payload.students_personal_ai != settings.students_personal_ai:
        _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "students_personal_ai",
                       {"value": settings.students_personal_ai}, {"value": payload.students_personal_ai}, payload.reason)
        settings.students_personal_ai = payload.students_personal_ai
    if payload.response_format is not None and payload.response_format != settings.response_format:
        _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "response_format",
                       {"value": settings.response_format}, {"value": payload.response_format}, payload.reason)
        settings.response_format = payload.response_format
    if payload.response_length is not None and payload.response_length != settings.response_length:
        _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "response_length",
                       {"value": settings.response_length}, {"value": payload.response_length}, payload.reason)
        settings.response_length = payload.response_length
    if payload.response_reasoning is not None and payload.response_reasoning != settings.response_reasoning:
        _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", "response_reasoning",
                       {"value": settings.response_reasoning}, {"value": payload.response_reasoning}, payload.reason)
        settings.response_reasoning = payload.response_reasoning
    for field in ("allow_student_response_format", "allow_student_response_length", "allow_student_response_reasoning"):
        value = getattr(payload, field, None)
        if value is not None and value != getattr(settings, field):
            _audit_setting(db, group_id, current_user, "setting_change", "settings_bulk", field,
                           {"value": getattr(settings, field)}, {"value": value}, payload.reason)
            setattr(settings, field, value)
    settings.disabled_tool_keys = sorted(set(payload.disabled_tool_keys))
    settings.disabled_counselor_ids = sorted(set(disabled_counselors))
    settings.default_counselor_id = default_id
    settings.revision += 1
    settings.updated_by = _username(current_user)
    # Forum switches are moderation-relevant: they also go to the forum log (#104).
    for change in _forum_settings_log(previous, settings, previous_tools):
        db.add(models.ForumModerationLog(group_id=group_id, actor_username=_username(current_user),
                                         action="settings_change", target_kind="settings", reason=change))
    db.commit()
    db.refresh(settings)
    return _serialize_settings(db, group_id, settings)

@router.get("/admin/groups")
async def list_groups(
    own: bool = False,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    # First class-list load with the invited email activates teacher shares.
    if accept_teacher_invitations(db, current_user):
        db.commit()
    # own=true: solo classi proprie o condivise anche per l'admin, le stesse
    # che il contesto della chat docenza accetta.
    query = owned_or_shared_group_query(db, current_user) if own else _visible_group_query(db, current_user)
    groups = query.order_by(models.StudentGroup.created_at.desc()).all()
    return _serialize_groups(db, groups, current_user)


@router.post("/admin/groups")
async def create_group(
    payload: schemas.StudentGroupCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nome classe obbligatorio")
    code = (payload.code or "").strip().upper() or _generate_code(db)
    if not GROUP_CODE_RE.fullmatch(code):
        raise HTTPException(status_code=400, detail="Codice classe non valido: formato GR-XXXXXX")
    if db.query(models.StudentGroup).filter(models.StudentGroup.code == code).first():
        raise HTTPException(status_code=409, detail="Codice classe gia' esistente")
    if payload.institution_id is not None:
        require_institution_teacher(db, current_user, payload.institution_id, lock=True)
    store_user_display_name(db, current_user)
    school = (payload.school or "").strip() or None
    level = _valid_level(payload.school_level)
    image_url = _valid_class_image_url(payload.image_url)
    group = models.StudentGroup(code=code, name=name, school=school, school_level=level,
                                institution_id=payload.institution_id,
                                description=(payload.description or "").strip() or None,
                                methodologies=(payload.methodologies or "").strip() or None,
                                context_visible_to_students=bool(payload.context_visible_to_students),
                                image_url=image_url,
                                owner_username=_username(current_user) or "")
    db.add(group)
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group, identity=current_user)


@router.put("/admin/groups/{group_id}")
async def update_group(
    group_id: int,
    payload: schemas.StudentGroupUpdate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    group = _require_visible_group(db, current_user, group_id)
    updates = payload.model_dump(exclude_unset=True)
    if "institution_id" in updates and updates["institution_id"] != group.institution_id:
        # A co-teacher can edit class metadata without gaining institute rights.
        target = updates["institution_id"] if updates["institution_id"] is not None else group.institution_id
        if target is not None:
            require_institution_teacher(db, current_user, target, lock=True)
    if "name" in updates:
        name = (updates["name"] or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="Nome classe obbligatorio")
        group.name = name
    if "is_active" in updates:
        group.is_active = bool(updates["is_active"])
    if "school" in updates:
        group.school = (updates["school"] or "").strip() or None
    if "school_level" in updates:
        group.school_level = _valid_level(updates["school_level"])
    if "institution_id" in updates:
        value = updates["institution_id"]
        group.institution_id = int(value) if value else None
    if "description" in updates:
        group.description = (updates["description"] or "").strip() or None
    if "methodologies" in updates:
        group.methodologies = (updates["methodologies"] or "").strip() or None
    if "context_visible_to_students" in updates:
        group.context_visible_to_students = bool(updates["context_visible_to_students"])
    if "image_url" in updates:
        group.image_url = _valid_class_image_url(updates["image_url"], group.id)
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group, identity=current_user)


@router.post("/admin/groups/{group_id}/image")
@router.post("/api/admin/groups/{group_id}/image")
async def upload_group_image(
    group_id: int,
    file: UploadFile = File(...),
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Carica un'immagine di copertina personalizzata per la classe."""
    group = _require_visible_group(db, current_user, group_id)
    contents = await file.read(MAX_CLASS_IMAGE_BYTES + 1)
    await file.close()
    if not contents:
        raise HTTPException(status_code=400, detail="Il file e' vuoto.")
    if len(contents) > MAX_CLASS_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="L'immagine supera i 5 MB.")
    # The client Content-Type is ignored: the real format comes from the magic bytes.
    ext = _sniff_class_image(contents)
    if not ext:
        raise HTTPException(
            status_code=400,
            detail="Formato non supportato. Usa PNG, JPG, WebP o GIF.",
        )

    os.makedirs(CLASS_IMAGES_STORAGE_DIR, exist_ok=True)
    for existing in glob.glob(os.path.join(CLASS_IMAGES_STORAGE_DIR, f"group_{group_id}.*")):
        try:
            os.remove(existing)
        except OSError:
            pass

    filename = f"group_{group_id}{ext}"
    dest_path = os.path.join(CLASS_IMAGES_STORAGE_DIR, filename)
    with open(dest_path, "wb") as fh:
        fh.write(contents)

    version_ts = int(datetime.now(UTC).timestamp())
    group.image_url = f"/api/groups/{group_id}/image?v={version_ts}"
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group, identity=current_user)


@router.get("/groups/{group_id}/image")
@router.get("/api/groups/{group_id}/image")
async def get_group_image(
    group_id: int,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(database.get_db),
):
    """Serve l'immagine di copertina solo a iscritti, docenti della classe e admin."""
    username = _username(current_user)
    allowed = (
        _visible_group_query(db, current_user).filter(models.StudentGroup.id == group_id).first() is not None
        or db.query(models.GroupMembership.id).filter(
            models.GroupMembership.group_id == group_id, models.GroupMembership.username == username,
        ).first() is not None
    )
    if not allowed:
        raise HTTPException(status_code=404, detail="Immagine di classe non trovata")
    for ext, mime in [
        (".jpg", "image/jpeg"),
        (".jpeg", "image/jpeg"),
        (".png", "image/png"),
        (".webp", "image/webp"),
        (".gif", "image/gif"),
    ]:
        path = os.path.join(CLASS_IMAGES_STORAGE_DIR, f"group_{group_id}{ext}")
        if os.path.isfile(path):
            return FileResponse(path, media_type=mime, headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})
    raise HTTPException(status_code=404, detail="Immagine di classe non trovata")


@router.delete("/admin/groups/{group_id}")
async def delete_group(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    group = _require_visible_group(db, current_user, group_id)
    if not _is_admin(current_user) and group.owner_username != _username(current_user):
        raise HTTPException(status_code=403, detail="Solo il creatore della classe puo' eliminarla")
    linked_plans = db.query(models.AdministrationPlan).filter(models.AdministrationPlan.group_id == group.id).count()
    if linked_plans:
        raise HTTPException(status_code=409, detail="La classe e' agganciata a piani di somministrazione: disattivarla invece di eliminarla")
    _delete_group_data(db, group)
    db.commit()
    _remove_group_image(group_id)
    return {"ok": True, "deleted": group_id}


def _delete_group_data(db: Session, group: models.StudentGroup) -> None:
    """Remove the class and everything linked to it (#1000).

    Tables with a cascading foreign key follow the class row; the rest hold
    a bare group id and are cleaned here. Assignments go after the class row:
    its path steps reference them with RESTRICT and leave with the paths.
    """
    gid = group.id
    for model, column in [
        (models.GroupMembership, models.GroupMembership.group_id),
        (models.TeacherNote, models.TeacherNote.group_id),
        (models.GroupShare, models.GroupShare.group_id),
        (models.ClassCouncilLink, models.ClassCouncilLink.group_id),
        (models.GoalCatalogEntry, models.GoalCatalogEntry.group_id),
    ]:
        db.query(model).filter(column == gid).delete(synchronize_session=False)
    db.query(models.PersonalGoal).filter(models.PersonalGoal.shared_group_id == gid).update(
        {models.PersonalGoal.shared_group_id: None}, synchronize_session=False
    )
    for notebook in db.query(models.TeacherPracticeNotebook).all():
        group_ids = schemas.normalize_practice_group_ids(notebook.group_ids)
        if gid in group_ids:
            notebook.group_ids = [g for g in group_ids if g != gid]
    db.delete(group)
    db.flush()
    db.query(models.TeacherAssignment).filter(models.TeacherAssignment.group_id == gid).delete(
        synchronize_session=False
    )


def _remove_group_image(group_id: int) -> None:
    for path in glob.glob(os.path.join(CLASS_IMAGES_STORAGE_DIR, f"group_{group_id}.*")):
        try:
            os.remove(path)
        except OSError:
            pass


# --- Condivisione classe con altri docenti -----------------------------------

@router.get("/admin/groups/{group_id}/shares")
async def list_group_shares(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Elenco delle condivisioni di una classe visibile."""
    _require_visible_group(db, current_user, group_id)
    shares = (
        db.query(models.GroupShare)
        .filter(models.GroupShare.group_id == group_id)
        .order_by(models.GroupShare.created_at.asc())
        .all()
    )
    return shares


@router.post("/admin/groups/{group_id}/shares", response_model=schemas.GroupShareResponse)
async def create_group_share(
    group_id: int,
    payload: schemas.GroupShareCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Condividi una classe con un altro utente (docente o admin).
    Solo il proprietario o un admin puo' condividere."""
    group = _require_group_manager(db, current_user, group_id)
    shared_with = (payload.shared_with_username or "").strip().lower()
    if not shared_with:
        raise HTTPException(status_code=400, detail="Username destinatario obbligatorio")
    if shared_with == (_username(current_user) or "").lower():
        raise HTTPException(status_code=400, detail="Non puoi condividere la classe con te stesso")
    role = _valid_share_role(payload.role)
    share, created = _create_share_if_absent(db, group, shared_with, role,
                                             _username(current_user) or "")
    if not created:
        raise HTTPException(status_code=409, detail="Classe gia' condivisa con questo utente")
    db.commit()
    db.refresh(share)
    return share


@router.delete("/admin/groups/{group_id}/shares/{share_id}")
async def delete_group_share(
    group_id: int,
    share_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Rimuovi una condivisione. Solo il proprietario o chi ha condiviso o un admin."""
    group = _require_visible_group(db, current_user, group_id)
    share = db.query(models.GroupShare).filter(models.GroupShare.id == share_id, models.GroupShare.group_id == group.id).first()
    if not share:
        raise HTTPException(status_code=404, detail="Condivisione non trovata")
    username = _username(current_user)
    if not _is_admin(current_user) and group.owner_username != username and share.granted_by_username != username:
        raise HTTPException(status_code=403, detail="Solo il proprietario, il condividitore o un admin puo' rimuovere la condivisione")
    from ..privacy.authz import revoke_grants_for_share
    revoke_grants_for_share(db, group.id, share.shared_with_username, revoked_by=_username(current_user) or "system")
    db.delete(share)
    db.commit()
    return {"ok": True, "deleted": share_id}


# --- Inviti per email (#836) --------------------------------------------------
# The teacher types an email; the student signs in or signs up through ai4auth
# (own password) and the invitation is accepted when that email opens the class
# link. Only there: ai4auth password signup does not verify the email, so the
# class code stays required. Counselorbot sends no email: the teacher sends the
# link from their own mail client. Local provider: students have no email.

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _require_email_invitations():
    if auth.local_provider_enabled():
        raise HTTPException(status_code=404, detail="email_invitations_unavailable")


def _serialize_invitation(invitation: models.GroupInvitation) -> dict:
    return {
        "id": invitation.id,
        "email": invitation.email,
        "invited_by": invitation.invited_by,
        "kind": invitation.kind,
        "role": invitation.role,
        "created_at": invitation.created_at.isoformat() if invitation.created_at else None,
        "sent_at": invitation.sent_at.isoformat() if invitation.sent_at else None,
    }


def _require_pending_invitation(db: Session, group_id: int, invitation_id: int,
                                kind: str = "student") -> models.GroupInvitation:
    invitation = db.query(models.GroupInvitation).filter(
        models.GroupInvitation.id == invitation_id,
        models.GroupInvitation.group_id == group_id,
        models.GroupInvitation.kind == kind,
        models.GroupInvitation.accepted_at.is_(None),
    ).first()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return invitation


def accept_invitation(db: Session, identity: dict, group: models.StudentGroup) -> bool:
    """Enrol the signed-in user if `group` invited their email; True if accepted."""
    email = (identity.get("email") or "").strip().lower()
    username = identity.get("username")
    if not email or not username:
        return False
    if is_test_member(username, group.owner_username):
        return False  # #835: owner and demo accounts never become students.
    invitation = db.query(models.GroupInvitation).filter(
        models.GroupInvitation.group_id == group.id,
        models.GroupInvitation.kind == "student",
        models.GroupInvitation.email == email,
        models.GroupInvitation.accepted_at.is_(None),
    ).first()
    if not invitation:
        return False
    ensure_membership(db, group.id, username, "teacher")
    invitation.accepted_at = datetime.now(UTC)
    invitation.accepted_username = username
    return True


def _require_group_manager(db: Session, identity, group_id: int) -> models.StudentGroup:
    """Owner or admin: who can already share the class today."""
    group = _require_visible_group(db, identity, group_id)
    if not _is_admin(identity) and group.owner_username != _username(identity):
        raise HTTPException(status_code=403, detail="Solo il proprietario della classe o un admin puo' gestire le condivisioni")
    return group


def _valid_share_role(role: str | None) -> str:
    value = (role or CO_TEACHER).strip().lower()
    if value not in (CO_TEACHER, TUTOR):
        raise HTTPException(status_code=400, detail="invalid_role")
    return value


def _create_share_if_absent(db: Session, group: models.StudentGroup, username: str,
                            role: str, granted_by: str) -> tuple[models.GroupShare, bool]:
    existing = db.query(models.GroupShare).filter(
        models.GroupShare.group_id == group.id,
        models.GroupShare.shared_with_username == username.lower(),
    ).first()
    if existing:
        return existing, False
    share = models.GroupShare(
        group_id=group.id,
        shared_with_username=username.lower(),
        granted_by_username=granted_by or "",
        role=role,
    )
    db.add(share)
    db.flush()
    from ..privacy.authz import sync_grants_for_share
    sync_grants_for_share(db, group.id, username.lower())
    return share, True


def _username_for_email(db: Session, email: str) -> str | None:
    row = db.query(models.UserDisplayName.username).filter(
        func.lower(models.UserDisplayName.email) == email
    ).order_by(models.UserDisplayName.username).first()
    return row[0] if row else None


def accept_teacher_invitations(db: Session, identity) -> int:
    """Create the co-teacher share for pending invitations matching the identity email.

    Fail-closed on email: only an exact (case-insensitive) match activates. The
    caller commits. Works on GET too: the colleague's first class-list load
    activates the share.
    """
    email = (identity.get("email") or "").strip().lower()
    username = _username(identity)
    if not email or not username:
        return 0
    invitations = db.query(models.GroupInvitation).filter(
        models.GroupInvitation.kind == "teacher",
        models.GroupInvitation.accepted_at.is_(None),
        func.lower(models.GroupInvitation.email) == email,
    ).all()
    accepted = 0
    for invitation in invitations:
        group = db.get(models.StudentGroup, invitation.group_id)
        if group is None:
            continue
        if group.owner_username != username:
            _create_share_if_absent(db, group, username, invitation.role or CO_TEACHER,
                                    invitation.invited_by)
        invitation.accepted_at = datetime.now(UTC)
        invitation.accepted_username = username
        accepted += 1
    return accepted


@router.get("/admin/groups/{group_id}/invitations")
async def list_group_invitations(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Pending email invitations of a visible class."""
    _require_email_invitations()
    _require_visible_group(db, current_user, group_id)
    rows = (
        db.query(models.GroupInvitation)
        .filter(
            models.GroupInvitation.group_id == group_id,
            models.GroupInvitation.kind == "student",
            models.GroupInvitation.accepted_at.is_(None),
        )
        .order_by(models.GroupInvitation.created_at.asc(), models.GroupInvitation.id.asc())
        .all()
    )
    return [_serialize_invitation(row) for row in rows]


@router.post("/admin/groups/{group_id}/invitations", status_code=201)
async def create_group_invitation(
    group_id: int,
    payload: schemas.GroupInvitationCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Invite one email to the class; the teacher never sets a password."""
    _require_email_invitations()
    group = _require_visible_group(db, current_user, group_id)
    email = (payload.email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="invalid_email")
    invitation = db.query(models.GroupInvitation).filter(
        models.GroupInvitation.group_id == group.id,
        models.GroupInvitation.email == email,
    ).first()
    if invitation and invitation.kind != "student":
        # Same email already reserved for a co-teacher in this class.
        raise HTTPException(status_code=409, detail="invitation_already_pending")
    if invitation and invitation.accepted_at is None:
        raise HTTPException(status_code=409, detail="invitation_already_pending")
    if invitation:  # accepted before (e.g. the student left): pending again
        invitation.accepted_at = None
        invitation.accepted_username = None
        invitation.sent_at = None
        invitation.invited_by = _username(current_user) or ""
    else:
        invitation = models.GroupInvitation(group_id=group.id, email=email, kind="student",
                                            invited_by=_username(current_user) or "")
        db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return _serialize_invitation(invitation)


@router.post("/admin/groups/{group_id}/invitations/{invitation_id}/sent")
async def mark_group_invitation_sent(
    group_id: int,
    invitation_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Record that the teacher (re)sent the link from their mail client."""
    _require_email_invitations()
    _require_visible_group(db, current_user, group_id)
    invitation = _require_pending_invitation(db, group_id, invitation_id, kind="student")
    invitation.sent_at = datetime.now(UTC)
    db.commit()
    db.refresh(invitation)
    return _serialize_invitation(invitation)


@router.delete("/admin/groups/{group_id}/invitations/{invitation_id}")
async def cancel_group_invitation(
    group_id: int,
    invitation_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Cancel a pending invitation: that email no longer joins automatically."""
    _require_email_invitations()
    _require_visible_group(db, current_user, group_id)
    invitation = _require_pending_invitation(db, group_id, invitation_id, kind="student")
    db.delete(invitation)
    db.commit()
    return {"ok": True, "deleted": invitation_id}



# --- Inviti co-docenti per email (#2 roles: co_teacher | tutor) --------------
# The owner (or an admin) invites a colleague by email. Until that email signs
# in, the invitation stays pending; the first authenticated request with the
# same identity email creates the GroupShare and marks it accepted. If the
# email already maps to a known staff account, the share is created at once.
# No email leaves the server: the frontend opens the mail client.

def _serialize_share(share: models.GroupShare) -> dict:
    return {
        "id": share.id,
        "group_id": share.group_id,
        "shared_with_username": share.shared_with_username,
        "granted_by_username": share.granted_by_username,
        "role": share.role or CO_TEACHER,
        "created_at": share.created_at.isoformat() if share.created_at else None,
    }


def _serialize_teacher_invitation(invitation: models.GroupInvitation) -> dict:
    return {
        **_serialize_invitation(invitation),
        "accepted_at": invitation.accepted_at.isoformat() if invitation.accepted_at else None,
        "accepted_username": invitation.accepted_username,
    }


@router.get("/admin/groups/{group_id}/teacher-invitations")
async def list_teacher_invitations(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Pending and accepted co-teacher invitations of a class."""
    _require_email_invitations()
    _require_group_manager(db, current_user, group_id)
    rows = (
        db.query(models.GroupInvitation)
        .filter(models.GroupInvitation.group_id == group_id, models.GroupInvitation.kind == "teacher")
        .order_by(models.GroupInvitation.created_at.asc(), models.GroupInvitation.id.asc())
        .all()
    )
    return [_serialize_teacher_invitation(row) for row in rows]


@router.post("/admin/groups/{group_id}/teacher-invitations", status_code=201)
async def create_teacher_invitation(
    group_id: int,
    payload: schemas.TeacherInvitationCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Invite a colleague; never reveals more than 'invited' or 'shared'."""
    _require_email_invitations()
    group = _require_group_manager(db, current_user, group_id)
    email = (payload.email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="invalid_email")
    role = _valid_share_role(payload.role)
    invited_by = _username(current_user) or ""

    invitation = db.query(models.GroupInvitation).filter_by(group_id=group.id, email=email).first()
    if invitation and invitation.kind != "teacher":
        # Same email already reserved for a student in this class.
        raise HTTPException(status_code=409, detail="invitation_already_pending")

    username = _username_for_email(db, email)
    if username and username != group.owner_username:
        share, _created = _create_share_if_absent(db, group, username, role, invited_by)
        if invitation is None:
            invitation = models.GroupInvitation(group_id=group.id, email=email, kind="teacher",
                                                role=role, invited_by=invited_by)
            db.add(invitation)
        else:
            invitation.role, invitation.invited_by = role, invited_by
        invitation.accepted_at = datetime.now(UTC)
        invitation.accepted_username = username
        db.commit()
        db.refresh(share)
        db.refresh(invitation)
        return {"status": "shared", "role": share.role or CO_TEACHER,
                "share": _serialize_share(share),
                "invitation": _serialize_teacher_invitation(invitation)}

    if invitation:
        invitation.role, invitation.invited_by = role, invited_by
        invitation.accepted_at = None
        invitation.accepted_username = None
        invitation.sent_at = None
    else:
        invitation = models.GroupInvitation(group_id=group.id, email=email, kind="teacher",
                                            role=role, invited_by=invited_by)
        db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return {"status": "invited", "role": role, "invitation": _serialize_teacher_invitation(invitation)}


async def _mark_teacher_invitation_sent(group_id: int, invitation_id: int, current_user, db: Session):
    """Record a (re)send from the teacher's mail client. Same for send and resend."""
    _require_email_invitations()
    _require_group_manager(db, current_user, group_id)
    invitation = _require_pending_invitation(db, group_id, invitation_id, kind="teacher")
    invitation.sent_at = datetime.now(UTC)
    db.commit()
    db.refresh(invitation)
    return _serialize_teacher_invitation(invitation)


@router.post("/admin/groups/{group_id}/teacher-invitations/{invitation_id}/sent")
async def mark_teacher_invitation_sent(
    group_id: int,
    invitation_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    return await _mark_teacher_invitation_sent(group_id, invitation_id, current_user, db)


@router.post("/admin/groups/{group_id}/teacher-invitations/{invitation_id}/resend")
async def resend_teacher_invitation(
    group_id: int,
    invitation_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    return await _mark_teacher_invitation_sent(group_id, invitation_id, current_user, db)


@router.delete("/admin/groups/{group_id}/teacher-invitations/{invitation_id}")
async def cancel_teacher_invitation(
    group_id: int,
    invitation_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Cancel a pending co-teacher invitation."""
    _require_email_invitations()
    _require_group_manager(db, current_user, group_id)
    invitation = _require_pending_invitation(db, group_id, invitation_id, kind="teacher")
    db.delete(invitation)
    db.commit()
    return {"ok": True, "deleted": invitation_id}


@router.get("/admin/groups/{group_id}/co-teachers")
async def list_co_teachers(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Current co-teachers with username, role and email when known."""
    _require_visible_group(db, current_user, group_id)
    shares = (
        db.query(models.GroupShare)
        .filter(models.GroupShare.group_id == group_id)
        .order_by(models.GroupShare.shared_with_username.asc())
        .all()
    )
    usernames = [share.shared_with_username for share in shares]
    info = {
        row.username: row
        for row in db.query(models.UserDisplayName).filter(models.UserDisplayName.username.in_(usernames))
    } if usernames else {}
    return [{
        "username": share.shared_with_username,
        "email": info[share.shared_with_username].email if share.shared_with_username in info else None,
        "display_name": (info[share.shared_with_username].display_name if share.shared_with_username in info else None),
        "role": share.role or CO_TEACHER,
        "granted_by_username": share.granted_by_username,
        "created_at": share.created_at.isoformat() if share.created_at else None,
    } for share in shares]


@router.put("/admin/groups/{group_id}/shares/{share_id}")
async def update_group_share_role(
    group_id: int,
    share_id: int,
    payload: schemas.GroupShareRoleUpdate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Change a share role; only the owner or an admin."""
    _require_group_manager(db, current_user, group_id)
    role = _valid_share_role(payload.role)
    share = db.query(models.GroupShare).filter(
        models.GroupShare.id == share_id,
        models.GroupShare.group_id == group_id,
    ).first()
    if not share:
        raise HTTPException(status_code=404, detail="Condivisione non trovata")
    share.role = role
    db.commit()
    db.refresh(share)
    return _serialize_share(share)


# --- Richieste di accesso alla classe (#1086) --------------------------------
# Un docente che conosce il codice della classe chiede al titolare (o a un
# admin) di entrare come co-docente. L'approvazione riusa GroupShare con lo
# stesso contratto degli inviti co-docenti (#1072); il rifiuto non crea nulla.

def _access_code(value: str | None) -> str:
    """Accept a plain class code or a class link and return the code."""
    raw = (value or "").strip()
    match = re.search(r"[?&]g=([A-Za-z0-9-]+)", raw)
    if match:
        return match.group(1).upper()
    return raw.upper()


def _serialize_access_request(request: models.GroupAccessRequest, group: models.StudentGroup | None = None,
                              requester: models.UserDisplayName | None = None) -> dict:
    return {
        "id": request.id,
        "group_id": request.group_id,
        "group_name": group.name if group is not None else None,
        "group_code": group.code if group is not None else None,
        "requester_username": request.requester_username,
        "requester_display_name": requester.display_name if requester is not None else None,
        "requester_email": requester.email if requester is not None else None,
        "status": request.status,
        "role": request.role or CO_TEACHER,
        "requested_at": request.requested_at.isoformat() if request.requested_at else None,
        "decided_at": request.decided_at.isoformat() if request.decided_at else None,
        "decided_by": request.decided_by,
    }


def _access_request_group_user(db: Session, request: models.GroupAccessRequest):
    return (db.get(models.StudentGroup, request.group_id),
            db.get(models.UserDisplayName, request.requester_username))


@router.get("/teacher/group-access-requests")
async def list_my_access_requests(
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Requests sent by the signed-in teacher, with the outcome."""
    username = _username(current_user) or ""
    rows = (
        db.query(models.GroupAccessRequest)
        .filter(models.GroupAccessRequest.requester_username == username.lower())
        .order_by(models.GroupAccessRequest.requested_at.desc(), models.GroupAccessRequest.id.desc())
        .all()
    )
    return [_serialize_access_request(row, *_access_request_group_user(db, row)) for row in rows]


@router.post("/teacher/group-access-requests", status_code=201)
async def create_access_request(
    payload: schemas.GroupAccessRequestCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Ask for access to a class by its code or class link; re-asking after a rejection reopens it."""
    username = (_username(current_user) or "").lower()
    code = _access_code(payload.code)
    if not username:
        raise HTTPException(status_code=403, detail="Identita' docente non valida")
    group = db.query(models.StudentGroup).filter(models.StudentGroup.code == code).first()
    if group is None or not group.is_active:
        raise HTTPException(status_code=404, detail="Classe non trovata")
    if group.owner_username == username:
        raise HTTPException(status_code=409, detail="Sei gia' il titolare di questa classe")
    if db.query(models.GroupShare.id).filter(
        models.GroupShare.group_id == group.id,
        models.GroupShare.shared_with_username == username,
    ).first():
        raise HTTPException(status_code=409, detail="Hai gia' accesso a questa classe")

    request = db.query(models.GroupAccessRequest).filter_by(
        group_id=group.id, requester_username=username,
    ).first()
    if request is not None and request.status == "pending":
        raise HTTPException(status_code=409, detail="Richiesta gia' in attesa")
    if request is None:
        request = models.GroupAccessRequest(group_id=group.id, requester_username=username)
        db.add(request)
    request.status = "pending"
    request.role = CO_TEACHER
    request.requested_at = datetime.now(UTC)
    request.decided_at = None
    request.decided_by = None
    db.commit()
    db.refresh(request)
    return _serialize_access_request(request, group)


@router.get("/admin/groups/{group_id}/access-requests")
async def list_group_access_requests(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Pending requests of a class; only the owner or an admin."""
    group = _require_group_manager(db, current_user, group_id)
    rows = (
        db.query(models.GroupAccessRequest)
        .filter(
            models.GroupAccessRequest.group_id == group.id,
            models.GroupAccessRequest.status == "pending",
        )
        .order_by(models.GroupAccessRequest.requested_at.asc(), models.GroupAccessRequest.id.asc())
        .all()
    )
    return [_serialize_access_request(row, group, db.get(models.UserDisplayName, row.requester_username))
            for row in rows]


def _require_pending_access_request(db: Session, group: models.StudentGroup,
                                    request_id: int) -> models.GroupAccessRequest:
    request = db.query(models.GroupAccessRequest).filter_by(id=request_id, group_id=group.id).first()
    if request is None:
        raise HTTPException(status_code=404, detail="Richiesta non trovata")
    if request.status != "pending":
        raise HTTPException(status_code=409, detail="Richiesta gia' decisa")
    return request


@router.post("/admin/groups/{group_id}/access-requests/{request_id}/approve")
async def approve_access_request(
    group_id: int,
    request_id: int,
    payload: schemas.GroupAccessRequestDecision | None = None,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Approve the request, creating the co-teacher share (role co_teacher by default)."""
    group = _require_group_manager(db, current_user, group_id)
    request = _require_pending_access_request(db, group, request_id)
    role = _valid_share_role(payload.role if payload is not None else None)
    share = None
    if request.requester_username != group.owner_username:
        share, _created = _create_share_if_absent(
            db, group, request.requester_username, role, _username(current_user) or "",
        )
    request.status = "approved"
    request.role = role
    request.decided_at = datetime.now(UTC)
    request.decided_by = _username(current_user) or ""
    db.commit()
    db.refresh(request)
    if share is not None:
        db.refresh(share)
    return {
        "status": "approved",
        "request": _serialize_access_request(request, group),
        "share": _serialize_share(share) if share is not None else None,
    }


@router.post("/admin/groups/{group_id}/access-requests/{request_id}/reject")
async def reject_access_request(
    group_id: int,
    request_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Reject the request; the teacher sees the outcome in their request list."""
    group = _require_group_manager(db, current_user, group_id)
    request = _require_pending_access_request(db, group, request_id)
    request.status = "rejected"
    request.decided_at = datetime.now(UTC)
    request.decided_by = _username(current_user) or ""
    db.commit()
    db.refresh(request)
    return {"status": "rejected", "request": _serialize_access_request(request, group)}


@router.get("/admin/groups/{group_id}/share-link")
async def class_share_link(
    group_id: int,
    request: Request,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Public class link and whether the teacher-pc tunnel is relevant."""
    from ..class_share_origin import class_share_origin
    group = _require_visible_group(db, current_user, group_id)
    origin, tunnel_required = class_share_origin(request)
    return {
        "group_id": group.id,
        "name": group.name,
        "code": group.code,
        "origin": origin,
        "tunnel_required": tunnel_required,
        "web_link": f"{origin}/gruppo?g={group.code}" if origin else "",
    }


# --- Dashboard classe: studenti, transcript, note, messaggi ------------------

def _require_student_result(db, current_user, group_id, username, **result_filter):
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    _require_group_member(db, group, username)
    result = db.query(models.QuestionnaireResult).filter_by(username=username, **result_filter).first()
    if result is None:
        raise HTTPException(status_code=404, detail="Sessione non trovata per questo studente")

    from ..privacy.authz import (
        authorize_data_access,
        is_resource_in_group_scope,
        principal_from_identity,
    )
    from ..privacy.types import ResourceRef

    res_ref = ResourceRef(
        kind="result",
        subject=username,
        owner_group=str(group_id),
        created_at=result.submitted_at,
    )
    if not is_resource_in_group_scope(db, res_ref, group_id, result_obj=result):
        raise HTTPException(status_code=404, detail="Sessione non trovata per questo studente")

    principal = principal_from_identity(current_user)
    decision = authorize_data_access(principal, "read_clear", res_ref, purpose="teaching", db=db)
    if not decision.allowed:
        raise HTTPException(status_code=404, detail="Sessione non trovata per questo studente")

    return result


@router.get("/admin/groups/{group_id}/students/{username}/results/{result_id}")
async def get_group_student_result(group_id: int, username: str, result_id: int, lang: str = "it",
                                   current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..teacher_results import result_detail
    result = _require_student_result(db, current_user, group_id, username, id=result_id)
    return result_detail(db, result, lang)


@router.get("/admin/groups/{group_id}/noticing")
async def get_class_noticing(group_id: int, lang: str = "it", instrument: Optional[str] = None,
                             days: Optional[int] = Query(None, ge=1, le=3650),
                             current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..class_noticing import class_noticing
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    return class_noticing(db, group, lang, instrument=instrument, days=days)


@router.post("/admin/groups/{group_id}/noticing")
async def generate_class_noticing(group_id: int, lang: str = "it", instrument: Optional[str] = None,
                                  days: Optional[int] = Query(None, ge=1, le=3650),
                                  current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..class_noticing import class_noticing
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    return class_noticing(db, group, lang, instrument=instrument, days=days, generate=True,
                          username=_username(current_user))


def _noticing_student(db, identity, group_id: int, username: str) -> models.StudentGroup:
    group = _require_visible_group(db, identity, group_id)
    _require_institution_membership(db, identity, group)
    _require_group_member(db, group, username)
    return group


@router.get("/admin/groups/{group_id}/students/{username}/noticing")
def get_student_journey_noticing(group_id: int, username: str, lang: str = "it",
                                 days: Optional[int] = Query(None, ge=1, le=3650), instrument: Optional[str] = None,
                                 current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..student_noticing import student_noticing
    group = _noticing_student(db, current_user, group_id, username)
    return student_noticing(db, group, username, lang, days=days, instrument=instrument)


@router.post("/admin/groups/{group_id}/students/{username}/noticing")
def generate_student_journey_noticing(group_id: int, username: str, chunk: str = Query(min_length=64, max_length=64),
                                      lang: str = "it", days: Optional[int] = Query(None, ge=1, le=3650),
                                      instrument: Optional[str] = None,
                                      current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..student_noticing import student_noticing
    group = _noticing_student(db, current_user, group_id, username)
    return student_noticing(db, group, username, lang, days=days, instrument=instrument,
                            chunk=chunk, actor=_username(current_user))


@router.get("/admin/groups/{group_id}/students/{username}/noticing-source")
def get_student_noticing_source(group_id: int, username: str, source: str = Query(min_length=1, max_length=300),
                                current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..student_noticing import source_detail
    return source_detail(db, _noticing_student(db, current_user, group_id, username), username, source)


@router.get("/admin/groups/{group_id}/students/{username}/results/{result_id}/noticing")
async def get_group_student_noticing(group_id: int, username: str, result_id: int, lang: str = "it",
                                     current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..teacher_noticing import noticing
    result = _require_student_result(db, current_user, group_id, username, id=result_id)
    return noticing(db, result, lang)


@router.post("/admin/groups/{group_id}/students/{username}/results/{result_id}/noticing")
async def generate_group_student_noticing(group_id: int, username: str, result_id: int, lang: str = "it",
                                          current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from ..teacher_noticing import noticing
    result = _require_student_result(db, current_user, group_id, username, id=result_id)
    return noticing(db, result, lang, generate=True)


@router.get("/admin/groups/{group_id}/students/{username}/results/{result_id}/pdf")
async def get_group_student_result_pdf(group_id: int, username: str, result_id: int, lang: str = "it",
                                       current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(get_db)):
    from .survey import questionnaire_pdf_response
    result = _require_student_result(db, current_user, group_id, username, id=result_id)
    return questionnaire_pdf_response(db, result, lang=lang)

@router.get("/admin/groups/{group_id}/students")
async def get_group_students(
    group_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Membri della classe con tutti i loro risultati, learner model e link Telegram."""
    from ..privacy.authz import (
        authorize_data_access,
        is_resource_in_group_scope,
        principal_from_identity,
    )
    from ..privacy.types import ResourceRef
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)

    principal = principal_from_identity(current_user)
    members = (
        db.query(models.GroupMembership)
        .filter(models.GroupMembership.group_id == group.id, real_membership())
        .order_by(models.GroupMembership.username)
        .all()
    )
    usernames = [member.username for member in members]
    results_by_user: dict[str, list] = {name: [] for name in usernames}
    linked: set[str] = set()
    profiles: dict[str, models.LearnerProfileRevision] = {}
    if usernames:
        for row in (
            db.query(models.QuestionnaireResult)
            .filter(models.QuestionnaireResult.username.in_(usernames))
            .order_by(models.QuestionnaireResult.submitted_at.desc())
            .all()
        ):
            results_by_user[row.username].append(row)
        linked = {
            name for (name,) in db.query(models.TelegramAccountLink.username)
            .filter(
                models.TelegramAccountLink.username.in_(usernames),
                models.TelegramAccountLink.revoked_at.is_(None),
            )
            .all()
        }
        rank = func.row_number().over(
            partition_by=models.LearnerProfileRevision.username,
            order_by=(models.LearnerProfileRevision.created_at.desc(), models.LearnerProfileRevision.id.desc()),
        ).label("rank")
        latest = (
            db.query(models.LearnerProfileRevision.id, rank)
            .filter(models.LearnerProfileRevision.username.in_(usernames))
            .subquery()
        )
        for rev in db.query(models.LearnerProfileRevision).join(
            latest, latest.c.id == models.LearnerProfileRevision.id
        ).filter(latest.c.rank == 1):
            profiles[rev.username] = rev
    students = []
    for member in members:
        all_results = results_by_user[member.username]
        authorized_results = []
        for row in all_results:
            res_ref = ResourceRef(
                kind="result",
                subject=member.username,
                owner_group=str(group.id),
                created_at=row.submitted_at,
            )
            if is_resource_in_group_scope(db, res_ref, group.id, result_obj=row):
                dec = authorize_data_access(principal, "read_clear", res_ref, purpose="teaching", db=db)
                if dec.allowed:
                    authorized_results.append(row)

        profile = profiles.get(member.username)

        # G5 fix: learner_profile is not exposed to teacher unless notebook category is granted
        notebook_dec = authorize_data_access(
            principal, "read_clear",
            ResourceRef(kind="notebook", subject=member.username, owner_group=str(group.id)),
            purpose="teaching", db=db
        )
        learner_profile_data = profile.data if (profile and notebook_dec.allowed) else None

        students.append({
            "username": member.username,
            "joined_via": member.joined_via,
            "telegram_linked": member.username in linked,
            "learner_profile": learner_profile_data,
            "results": [
                {
                    "id": row.id,
                    "session_id": row.session_id,
                    "questionnaire_type": row.questionnaire_type,
                    "scores": row.scores,
                    "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
                }
                for row in authorized_results
            ],
        })
    return {"group_id": group.id, "students": students}


@router.get("/admin/groups/{group_id}/students/{username}/conversation/{session_id}")
async def get_group_student_conversation(
    group_id: int,
    username: str,
    session_id: str,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Transcript di una sessione di uno studente della classe (informativa nell'invito)."""
    from ..privacy.authz import authorize_data_access, principal_from_identity
    from ..privacy.types import ResourceRef
    from .survey import _session_conversation_messages

    result = _require_student_result(db, current_user, group_id, username, session_id=session_id)
    principal = principal_from_identity(current_user)
    conv_ref = ResourceRef(
        kind="conversation",
        subject=username,
        owner_group=str(group_id),
        created_at=result.submitted_at,
    )
    decision = authorize_data_access(principal, "read_clear", conv_ref, purpose="teaching", db=db)
    if not decision.allowed:
        raise HTTPException(status_code=404, detail="Sessione non trovata per questo studente")
    return _session_conversation_messages(db, session_id)


@router.get("/admin/groups/{group_id}/notes")
async def list_teacher_notes(
    group_id: int,
    username: Optional[str] = None,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    query = db.query(models.TeacherNote).filter(models.TeacherNote.group_id == group.id)
    if username:
        query = query.filter(models.TeacherNote.username == username)
    notes = query.order_by(models.TeacherNote.created_at.desc()).all()
    return [_serialize_note(note) for note in notes]


@router.post("/admin/groups/{group_id}/notes")
async def create_teacher_note(
    group_id: int,
    payload: schemas.TeacherNoteCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    text = (payload.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Testo nota obbligatorio")
    _require_group_member(db, group, payload.username)
    note = models.TeacherNote(
        group_id=group.id,
        username=payload.username,
        author_username=_username(current_user) or "",
        kind="note",
        text=text,
        visible_to_student=bool(payload.visible_to_student),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return _serialize_note(note)


@router.delete("/admin/teacher-notes/{note_id}")
async def delete_teacher_note(
    note_id: int,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    note = db.query(models.TeacherNote).filter(models.TeacherNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Nota non trovata")
    if note.group_id:
        group = _require_visible_group(db, current_user, note.group_id)
        _require_institution_membership(db, current_user, group)
    if not _is_admin(current_user) and note.author_username != _username(current_user):
        raise HTTPException(status_code=403, detail="Solo l'autore o un admin puo' eliminare la nota")
    db.delete(note)
    db.commit()
    return {"ok": True, "deleted": note_id}


@router.post("/admin/groups/{group_id}/messages")
async def send_teacher_message(
    group_id: int,
    payload: schemas.TeacherNoteCreate,
    current_user=Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Messaggio docente->studente: sempre visibile nel profilo web dello studente,
    recapitato anche via bot Telegram se lo studente e' collegato."""
    from .. import telegram_bot, telegram_state

    group = _require_visible_group(db, current_user, group_id)
    _require_institution_membership(db, current_user, group)
    text = (payload.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Testo messaggio obbligatorio")
    _require_group_member(db, group, payload.username)

    note = models.TeacherNote(
        group_id=group.id,
        username=payload.username,
        author_username=_username(current_user) or "",
        kind="message",
        text=text,
        visible_to_student=True,
    )
    db.add(note)

    delivered = None
    link = (
        db.query(models.TelegramAccountLink)
        .filter(
            models.TelegramAccountLink.username == payload.username,
            models.TelegramAccountLink.revoked_at.is_(None),
        )
        .first()
    )
    if link and telegram_bot.bot_enabled():
        state = (
            db.query(models.TelegramConversationState)
            .filter(models.TelegramConversationState.telegram_user_id == link.telegram_user_id)
            .first()
        )
        language = state.language if state else "it"
        header = telegram_state.BOT_TEXTS["teacher_message"].get(language) or telegram_state.BOT_TEXTS["teacher_message"]["en"]
        try:
            await telegram_bot.send_message(link.telegram_chat_id, f"{header}\n{text}")
            delivered = True
        except Exception:
            delivered = False
    note.telegram_delivered = delivered
    db.commit()
    db.refresh(note)
    return _serialize_note(note)


# --- Lato studente ------------------------------------------------------------

@router.post("/groups/join")
async def join_group(
    payload: schemas.GroupJoinRequest,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Lo studente autenticato entra nella classe con il codice dell'invito del docente."""
    group = (
        db.query(models.StudentGroup)
        .filter(
            func.upper(models.StudentGroup.code) == payload.code.strip().upper(),
            models.StudentGroup.is_active.is_(True),
        )
        .first()
    )
    if not group:
        raise HTTPException(status_code=404, detail="Classe non trovata")
    if is_test_member(current_user["username"], group.owner_username):
        # Owner and view-as demo accounts are not students of the class (#835).
        raise HTTPException(status_code=403, detail="group_join_not_a_student")
    already_member = (
        db.query(models.GroupMembership.id)
        .filter(
            models.GroupMembership.group_id == group.id,
            models.GroupMembership.username == current_user["username"],
        )
        .first()
        is not None
    )
    accept_invitation(db, current_user, group)  # invited email: joined_via="teacher"
    ensure_membership(db, group.id, current_user["username"], "web")
    db.commit()
    return {"group_id": group.id, "code": group.code, "name": group.name, "already_member": already_member}


@router.get("/user/groups")
async def get_my_groups(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Classi a cui lo studente autenticato e' iscritto."""
    memberships = (
        db.query(models.GroupMembership)
        .filter(models.GroupMembership.username == current_user["username"])
        .order_by(models.GroupMembership.created_at.desc())
        .all()
    )
    groups = []
    for membership in memberships:
        group = db.query(models.StudentGroup).filter(models.StudentGroup.id == membership.group_id).first()
        if not group:
            continue
        groups.append({
            "membership_id": membership.id,
            "group_id": group.id,
            "code": group.code,
            "name": group.name,
            "joined_via": membership.joined_via,
            "joined_at": membership.created_at.isoformat() if membership.created_at else None,
        })
    return groups


@router.delete("/user/groups/{membership_id}")
async def leave_group(
    membership_id: int,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    membership = (
        db.query(models.GroupMembership)
        .filter(
            models.GroupMembership.id == membership_id,
            models.GroupMembership.username == current_user["username"],
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=404, detail="Iscrizione non trovata")
    from ..privacy.authz import revoke_grants_for_membership
    revoke_grants_for_membership(db, membership.group_id, membership.username, revoked_by=current_user["username"])
    db.delete(membership)
    db.commit()
    return {"ok": True, "left": membership_id}


@router.get("/user/teacher-notes")
async def get_my_teacher_notes(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Note e messaggi del docente visibili allo studente autenticato (web-first)."""
    notes = (
        db.query(models.TeacherNote)
        .filter(
            models.TeacherNote.username == current_user["username"],
            models.TeacherNote.visible_to_student.is_(True),
        )
        .order_by(models.TeacherNote.created_at.desc())
        .all()
    )
    return [_serialize_note(note) for note in notes]
