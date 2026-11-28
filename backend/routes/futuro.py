"""«Pensare il futuro»: lettura descrittiva e note condivise studente-docente.

La lettura e' visibile allo studente proprietario e ai docenti della classe.
Le note sono append-only: nessuno modifica o cancella quelle altrui. Le
autorizzazioni riusano il Noticing esistente: classe visibile e appartenenza
corrente dello studente per il docente; solo la propria conversazione per lo
studente.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import auth, database, models
from ..futuro_notice import add_note, futuro_notice, list_notes
from .groups import (
    _require_group_member,
    _require_institution_membership,
    _visible_group_query,
)

router = APIRouter()


class NoteWrite(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


def _student_group(db: Session, username: str, group_id: int | None = None):
    query = (
        db.query(models.StudentGroup)
        .join(models.GroupMembership, models.GroupMembership.group_id == models.StudentGroup.id)
        .filter(models.GroupMembership.username == username, models.StudentGroup.is_active.is_(True))
        .order_by(models.StudentGroup.id)
    )
    if group_id is not None:
        query = query.filter(models.StudentGroup.id == group_id)
    group = query.first()
    if group is None:
        raise HTTPException(status_code=404, detail="Classe non trovata")
    return group


def _teacher_group(db: Session, identity, group_id: int, username: str):
    group = _visible_group_query(db, identity).filter(models.StudentGroup.id == group_id).first()
    if group is None:
        raise HTTPException(status_code=403, detail="Classe non accessibile")
    _require_institution_membership(db, identity, group)
    _require_group_member(db, group, username)
    return group


def _username(identity) -> str:
    return identity.get("username") if isinstance(identity, dict) else getattr(identity, "username", "")


@router.get("/user/futuro-notice")
def get_own_futuro_notice(lang: str = "it", group_id: int | None = Query(default=None, gt=0),
                          current_user=Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    username = _username(current_user)
    group = _student_group(db, username, group_id)
    return futuro_notice(db, group, username, lang)


@router.post("/user/futuro-notice")
def generate_own_futuro_notice(chunk: str = Query(min_length=64, max_length=64), lang: str = "it",
                               group_id: int | None = Query(default=None, gt=0),
                               current_user=Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    username = _username(current_user)
    group = _student_group(db, username, group_id)
    return futuro_notice(db, group, username, lang, chunk=chunk, actor=username)


@router.get("/user/futuro-notice/notes")
def get_own_futuro_notes(group_id: int | None = Query(default=None, gt=0),
                         current_user=Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    username = _username(current_user)
    group = _student_group(db, username, group_id)
    return list_notes(db, group.id, username)


@router.post("/user/futuro-notice/notes", status_code=201)
def write_own_futuro_note(payload: NoteWrite, group_id: int | None = Query(default=None, gt=0),
                          current_user=Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    username = _username(current_user)
    group = _student_group(db, username, group_id)
    return add_note(db, group.id, username, username, "student", payload.text)


@router.get("/admin/groups/{group_id}/students/{username}/futuro-notice")
def get_student_futuro_notice(group_id: int, username: str, lang: str = "it",
                              current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(database.get_db)):
    group = _teacher_group(db, current_user, group_id, username)
    return futuro_notice(db, group, username, lang)


@router.post("/admin/groups/{group_id}/students/{username}/futuro-notice")
def generate_student_futuro_notice(group_id: int, username: str,
                                   chunk: str = Query(min_length=64, max_length=64), lang: str = "it",
                                   current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(database.get_db)):
    group = _teacher_group(db, current_user, group_id, username)
    return futuro_notice(db, group, username, lang, chunk=chunk, actor=_username(current_user))


@router.get("/admin/groups/{group_id}/students/{username}/futuro-notice/notes")
def get_student_futuro_notes(group_id: int, username: str,
                             current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(database.get_db)):
    group = _teacher_group(db, current_user, group_id, username)
    return list_notes(db, group.id, username)


@router.post("/admin/groups/{group_id}/students/{username}/futuro-notice/notes", status_code=201)
def write_student_futuro_note(group_id: int, username: str, payload: NoteWrite,
                              current_user=Depends(auth.get_current_plan_manager), db: Session = Depends(database.get_db)):
    group = _teacher_group(db, current_user, group_id, username)
    author = _username(current_user)
    return add_note(db, group.id, username, author, "teacher", payload.text)
