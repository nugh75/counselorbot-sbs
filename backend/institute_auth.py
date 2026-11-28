"""Fornitore di identità «institute» per il server di scuola (#209).

Attivo solo con ``COUNSELORBOT_PROFILE=school-server`` e
``AUTH_PROVIDER=institute``. Gli account d'istituto hanno ruoli distinti —
admin d'istituto, docente, studente — e password Argon2 (``auth``). Il primo
admin nasce dal comando ``python -m backend.manage create-admin``: nessuna
credenziale nel ``.env`` né wizard web.

Le sessioni riusano ``cb_session`` e la tabella ``local_sessions``; il ruolo
viene sempre riletto dall'account a ogni richiesta, così una disattivazione
vale subito. I link di reimpostazione sono monouso, salvati solo come SHA-256,
confrontati in tempo costante e con scadenza.
"""
import hashlib
import os
import re
import secrets
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import auth, database, local_auth, models
from .local_pairing import RateLimiter
from .request_origin import request_origin

ROLE_ADMIN = "institute_admin"
ROLE_TEACHER = "teacher"
ROLE_STUDENT = "student"
ASSIGNABLE_ROLES = (ROLE_TEACHER, ROLE_STUDENT)
ROLE_GROUPS = {
    ROLE_ADMIN: ["docenti", "admins"],
    ROLE_TEACHER: ["docenti"],
    ROLE_STUDENT: ["studenti"],
}
RESET_TTL = timedelta(hours=1)
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
_USERNAME = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")

limiter = RateLimiter()
# Hash Argon2 fisso per il login di account inesistenti/disattivati: il lavoro
# di verifica avviene comunque, evitando l'enumerazione degli username via timing.
_DUMMY_PASSWORD_HASH = auth.get_password_hash(secrets.token_urlsafe(32))


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now():
    return local_auth._now()


def _normalize_username(value) -> str:
    username = str(value or "").strip().lower()
    if not _USERNAME.fullmatch(username):
        raise HTTPException(status_code=400, detail="invalid_username")
    return username


def _validate_password(value) -> str:
    password = value if isinstance(value, str) else ""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail="invalid_password")
    return password


def _client_ip(request: Request) -> str:
    return (
        request_origin(request.headers).client_ip
        or (request.client.host if request.client else None)
        or "unknown"
    )


def _rate_limited(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="rate_limited",
        headers={"Retry-After": str(retry_after)},
    )


def _account_public(account: models.InstituteAccount) -> dict:
    return {
        "id": account.id,
        "username": account.username,
        "role": account.role,
        "display_name": account.display_name,
        "is_active": bool(account.is_active),
        "must_change_password": bool(account.must_change_password),
    }


def _account_by_username(db: Session, username: str) -> Optional[models.InstituteAccount]:
    return db.query(models.InstituteAccount).filter(
        models.InstituteAccount.username == username
    ).first()


def _revoke_sessions(db: Session, username: str, keep_token_hash: Optional[str] = None) -> None:
    query = db.query(models.LocalSession).filter(
        models.LocalSession.username == username,
        models.LocalSession.revoked_at.is_(None),
    )
    if keep_token_hash is not None:
        query = query.filter(models.LocalSession.token_hash != keep_token_hash)
    query.update({models.LocalSession.revoked_at: _now()}, synchronize_session=False)


def _consume_reset_links(db: Session, account_id: int) -> None:
    db.query(models.InstitutePasswordReset).filter(
        models.InstitutePasswordReset.account_id == account_id,
        models.InstitutePasswordReset.used_at.is_(None),
    ).update({models.InstitutePasswordReset.used_at: _now()}, synchronize_session=False)


def _provider() -> None:
    if not auth.institute_provider_enabled():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")


# --------------------------------------------------------------------------- #
# Identità
# --------------------------------------------------------------------------- #

def identity_from_request(request: Request) -> Optional[dict]:
    """Identità dell'account d'istituto dalla sessione ``cb_session``, o None."""
    token = request.cookies.get(local_auth.COOKIE_NAME)
    if not token:
        return None
    now = _now()
    with local_auth._open_session() as db:
        row = db.query(models.LocalSession).filter(
            models.LocalSession.token_hash == _hash(token)
        ).first()
        if row is None or row.revoked_at is not None or row.expires_at <= now:
            return None
        account = _account_by_username(db, row.username)
        if account is None or not account.is_active:
            return None
        if now - row.last_seen_at >= local_auth.LAST_SEEN_INTERVAL:
            row.last_seen_at = now
            row.expires_at = now + local_auth.SESSION_TTL[row.kind]
            db.commit()
        return {
            "email": "",
            "username": account.username,
            "name": account.display_name or account.username,
            "groups": list(ROLE_GROUPS[account.role]),
            "is_admin": account.role == ROLE_ADMIN,
            "is_researcher": False,
            "authenticated": True,
            "must_change_password": bool(account.must_change_password),
        }


# --------------------------------------------------------------------------- #
# Login / sessione
# --------------------------------------------------------------------------- #

class LoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ResetRequest(BaseModel):
    token: str
    new_password: str


def _secure_cookie(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
    return request.url.scheme == "https" or forwarded == "https"


router = APIRouter(prefix="/institute-auth", tags=["institute-auth"],
                   dependencies=[Depends(_provider)])


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(database.get_db)):
    ip = _client_ip(request)
    retry = limiter.check_ip(ip)
    if retry is not None:
        raise _rate_limited(retry)
    username = payload.username.strip().lower()
    retry = limiter.check_user(username)
    if retry is not None:
        raise _rate_limited(retry)

    account = _account_by_username(db, username)
    active = account is not None and account.is_active
    password_ok = auth.verify_password(
        payload.password,
        account.password_hash if active else _DUMMY_PASSWORD_HASH,
    )
    if not (active and password_ok):
        limiter.failure(ip)
        limiter.user_failure(username)
        # Nessuna differenza tra utente inesistente, disattivato e password errata.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")

    limiter.success(ip)
    limiter.user_success(username)
    kind = "student" if account.role == ROLE_STUDENT else "teacher"
    token = local_auth.create_session(
        db, account.username, kind, device_label=None, is_admin=account.role == ROLE_ADMIN
    )
    response = JSONResponse({
        "username": account.username,
        "role": account.role,
        "is_admin": account.role == ROLE_ADMIN,
        "must_change_password": bool(account.must_change_password),
    })
    local_auth.set_session_cookie(response, token, kind, is_local=not _secure_cookie(request))
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, db: Session = Depends(database.get_db)):
    token = request.cookies.get(local_auth.COOKIE_NAME)
    if token:
        row = db.query(models.LocalSession).filter(
            models.LocalSession.token_hash == _hash(token)
        ).first()
        if row is not None and row.revoked_at is None:
            row.revoked_at = _now()
            db.commit()
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(local_auth.COOKIE_NAME, path="/")
    return response


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(payload: ChangePasswordRequest, request: Request,
                    identity: dict = Depends(auth.get_identity),
                    db: Session = Depends(database.get_db)):
    if not identity.get("authenticated"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Non autenticato")
    account = _account_by_username(db, identity["username"])
    if account is None or not account.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Non autenticato")
    if not auth.verify_password(payload.current_password, account.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    account.password_hash = auth.get_password_hash(_validate_password(payload.new_password))
    account.must_change_password = False
    account.updated_at = _now()
    token = request.cookies.get(local_auth.COOKIE_NAME)
    _revoke_sessions(db, account.username, keep_token_hash=_hash(token) if token else None)
    _consume_reset_links(db, account.id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_with_token(payload: ResetRequest, request: Request,
                     db: Session = Depends(database.get_db)):
    ip = _client_ip(request)
    retry = limiter.check_ip(ip)
    if retry is not None:
        raise _rate_limited(retry)
    new_password = _validate_password(payload.new_password)
    now = _now()
    row = db.query(models.InstitutePasswordReset).filter(
        models.InstitutePasswordReset.token_hash == _hash(payload.token)
    ).first()
    if (
        row is None
        or not secrets.compare_digest(row.token_hash, _hash(payload.token))
        or row.used_at is not None
        or row.expires_at <= now
    ):
        limiter.failure(ip)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_or_expired_token")
    account = db.get(models.InstituteAccount, row.account_id)
    if account is None or not account.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_or_expired_token")
    account.password_hash = auth.get_password_hash(new_password)
    account.must_change_password = False
    account.updated_at = now
    _consume_reset_links(db, account.id)
    _revoke_sessions(db, account.username)
    db.commit()
    limiter.success(ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --------------------------------------------------------------------------- #
# Gestione utenti dell'admin d'istituto
# --------------------------------------------------------------------------- #

admin_router = APIRouter(prefix="/institute-admin", tags=["institute-admin"],
                         dependencies=[Depends(_provider)])


class CreateUserRequest(BaseModel):
    username: str
    role: str
    temporary_password: str
    display_name: Optional[str] = None


class UpdateUserRequest(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None


class ResetPasswordRequest(BaseModel):
    temporary_password: Optional[str] = None


def _target(db: Session, account_id: int) -> models.InstituteAccount:
    account = db.get(models.InstituteAccount, account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not_found")
    return account


@admin_router.get("/users")
def list_users(_admin: dict = Depends(auth.get_current_active_admin),
               db: Session = Depends(database.get_db)):
    accounts = db.query(models.InstituteAccount).order_by(
        models.InstituteAccount.role, models.InstituteAccount.username
    ).all()
    return {"users": [_account_public(account) for account in accounts]}


@admin_router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(payload: CreateUserRequest, _admin: dict = Depends(auth.get_current_active_admin),
                db: Session = Depends(database.get_db)):
    username = _normalize_username(payload.username)
    if payload.role not in ASSIGNABLE_ROLES:
        raise HTTPException(status_code=400, detail="invalid_role")
    password = _validate_password(payload.temporary_password)
    if _account_by_username(db, username) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="username_taken")
    now = _now()
    account = models.InstituteAccount(
        username=username,
        password_hash=auth.get_password_hash(password),
        role=payload.role,
        display_name=(payload.display_name or "").strip()[:120] or None,
        is_active=True,
        must_change_password=True,
        created_at=now,
        updated_at=now,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return _account_public(account)


@admin_router.patch("/users/{account_id}")
def update_user(account_id: int, payload: UpdateUserRequest,
                admin: dict = Depends(auth.get_current_active_admin),
                db: Session = Depends(database.get_db)):
    account = _target(db, account_id)
    if account.role not in ASSIGNABLE_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    if payload.role is not None:
        if payload.role not in ASSIGNABLE_ROLES:
            raise HTTPException(status_code=400, detail="invalid_role")
        account.role = payload.role
    if payload.is_active is not None:
        if not payload.is_active and account.username == admin.get("username"):
            raise HTTPException(status_code=400, detail="cannot_deactivate_self")
        account.is_active = payload.is_active
        if not payload.is_active:
            _revoke_sessions(db, account.username)
    account.updated_at = _now()
    db.commit()
    db.refresh(account)
    return _account_public(account)


@admin_router.post("/users/{account_id}/reset-password")
def reset_password(account_id: int, payload: Optional[ResetPasswordRequest] = None,
                   _admin: dict = Depends(auth.get_current_active_admin),
                   db: Session = Depends(database.get_db)):
    """Password temporanea (da cambiare al primo accesso) o link monouso."""
    account = _target(db, account_id)
    if account.role not in ASSIGNABLE_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    now = _now()
    if payload is not None and payload.temporary_password:
        account.password_hash = auth.get_password_hash(_validate_password(payload.temporary_password))
        account.must_change_password = True
        account.updated_at = now
        _consume_reset_links(db, account.id)
        _revoke_sessions(db, account.username)
        db.commit()
        return {"mode": "temporary_password"}

    token = secrets.token_urlsafe(32)
    db.query(models.InstitutePasswordReset).filter(
        models.InstitutePasswordReset.account_id == account.id,
        models.InstitutePasswordReset.used_at.is_(None),
    ).update({models.InstitutePasswordReset.used_at: now}, synchronize_session=False)
    db.add(models.InstitutePasswordReset(
        account_id=account.id,
        token_hash=_hash(token),
        created_at=now,
        expires_at=now + RESET_TTL,
        used_at=None,
    ))
    db.commit()
    origin = os.environ.get("COUNSELORBOT_PUBLIC_ORIGIN", "").rstrip("/")
    return {
        "mode": "link",
        # Il token sta nel frammento: non arriva ai log di proxy/backend.
        "link": f"{origin}/reimposta-password#t={token}",
        "expires_at": (now + RESET_TTL).isoformat(),
    }
