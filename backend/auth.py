"""Autenticazione: fornitore `ai4auth` (default) o `local` (ADR-0002 §3).

`AUTH_PROVIDER=local` (app docente) usa le sessioni `cb_session` di
`local_auth` e ignora intestazioni `Remote-*` e ai4auth. Con `ai4auth` il
percorso preferito usa gli header iniettati da un proxy fidato e firmati
con un segreto condiviso. Se il proxy non e' ancora configurato per il
segreto, il backend valida il cookie della richiesta direttamente presso
ai4auth prima di leggere l'identita'.
"""
import os
import secrets

import httpx
from fastapi import Depends, HTTPException, Request, status
from passlib.context import CryptContext
from starlette.concurrency import run_in_threadpool

# `institute` (#212) non esiste ancora: un valore sconosciuto blocca l'avvio
# invece di lasciare tutti anonimi.
AUTH_PROVIDER = os.environ.get("AUTH_PROVIDER", "ai4auth").strip().lower() or "ai4auth"
if AUTH_PROVIDER not in ("ai4auth", "local", "institute"):
    raise RuntimeError(
        f"AUTH_PROVIDER must be 'ai4auth', 'local' or 'institute', not {AUTH_PROVIDER!r}"
    )


def _check_profile_provider() -> None:
    # Il PC del docente non ha ai4auth: senza il fornitore locale nessuno sarebbe admin.
    # Import pigro: il forum importa auth e il suo grafo non deve crescere.
    from .install_profile import school_server, teacher_pc

    if teacher_pc() and AUTH_PROVIDER != "local":
        raise RuntimeError("COUNSELORBOT_PROFILE=teacher-pc requires AUTH_PROVIDER=local")
    # Il fornitore d'istituto esiste solo sul server di scuola (#209).
    if AUTH_PROVIDER == "institute" and not school_server():
        raise RuntimeError("AUTH_PROVIDER=institute requires COUNSELORBOT_PROFILE=school-server")


_check_profile_provider()

# Gruppi ai4auth che abilitano la dashboard admin (lista separata da virgole).
# `admins` (superadmin globale) e' sempre incluso; aggiungi gruppi per-servizio
# via env ADMIN_GROUPS, es. "admins,counselorbot-sbs-admin".
# Retrocompatibile con la vecchia env single-group ADMIN_GROUP.
_admin_groups_env = os.environ.get("ADMIN_GROUPS") or os.environ.get("ADMIN_GROUP", "admins")
ADMIN_GROUPS = {g.strip() for g in _admin_groups_env.split(",") if g.strip()}
ADMIN_GROUPS.add("admins")
RESEARCH_GROUP_MARKERS = ("ricerc", "research", "researcher")
# Speculare a TEACHER_MARKERS in frontend/src/lib/roles.ts
TEACHER_GROUP_MARKERS = ("docent", "insegnant", "teacher", "educator", "professor", "faculty", "staff")
FORWARD_AUTH_SHARED_SECRET = os.environ.get("FORWARD_AUTH_SHARED_SECRET", "")
AI4AUTH_VERIFY_URL = os.environ.get(
    "AI4AUTH_VERIFY_URL", "https://auth.ai4educ.org/api/verify"
).strip()
# Hostname pubblico del servizio: ai4auth autorizza per-hostname tramite la
# access matrix, quindi la verifica diretta del cookie deve presentarsi con
# l'host pubblico (non "ai4auth:9091", che non ha entry in matrice).
AI4AUTH_PUBLIC_HOST = os.environ.get("AI4AUTH_PUBLIC_HOST", "").strip()

# Mantenuto solo per il bootstrap dell'utente admin locale (seed) — non usato
# per il login, che passa interamente da ai4auth.
# Parametri Argon2id espliciti (P5, 02 §4.3): uguali ai default di passlib 1.7.4 (RFC 9106,
# sopra il minimo OWASP m=19 MiB t=2 p=1), fissati perché un aggiornamento non li cambi in silenzio.
# Se cambiano, `deprecated="auto"` segnala il rehash degli hash esistenti.
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto", argon2__type="ID",
                           argon2__memory_cost=65536, argon2__rounds=3, argon2__parallelism=4)


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def _parse_groups(raw: str):
    return [g.strip() for g in (raw or "").split(",") if g.strip()]


def _is_researcher(groups) -> bool:
    lowered = [str(g).lower() for g in groups or []]
    return any(marker in group for group in lowered for marker in RESEARCH_GROUP_MARKERS)


def local_provider_enabled() -> bool:
    return AUTH_PROVIDER == "local"


def institute_provider_enabled() -> bool:
    return AUTH_PROVIDER == "institute"


def _anonymous_identity() -> dict:
    return {
        "email": "",
        "username": "",
        "name": "",
        "groups": [],
        "is_admin": False,
        "is_researcher": False,
        "authenticated": False,
        "auth_provider": AUTH_PROVIDER,
    }


def _identity_from_headers(headers) -> dict:
    email = headers.get("Remote-Email", "") or ""
    username = headers.get("Remote-User", "") or ""
    name = headers.get("Remote-Name", "") or ""
    groups = _parse_groups(headers.get("Remote-Groups", ""))
    return {
        "email": email,
        "username": username or email,
        "name": name,
        "groups": groups,
        "is_admin": bool(ADMIN_GROUPS & set(groups)),
        "is_researcher": _is_researcher(groups),
        "authenticated": bool(username or email),
        "auth_provider": "ai4auth",
    }


async def get_identity(request: Request) -> dict:
    """Identita' certificata dal proxy o verificata direttamente con ai4auth,
    oppure della sessione locale con `AUTH_PROVIDER=local`."""
    if local_provider_enabled():
        from . import local_auth

        identity = await run_in_threadpool(local_auth.identity_from_request, request)
        if identity is None:
            return _anonymous_identity()
        return {**identity, "auth_provider": "local"}

    if institute_provider_enabled():
        from . import institute_auth

        identity = await run_in_threadpool(institute_auth.identity_from_request, request)
        if identity is None:
            return _anonymous_identity()
        return {**identity, "auth_provider": "institute"}

    supplied_secret = request.headers.get("X-Forwarded-Auth-Secret", "")
    trusted = bool(FORWARD_AUTH_SHARED_SECRET) and secrets.compare_digest(
        supplied_secret, FORWARD_AUTH_SHARED_SECRET
    )
    if trusted:
        return _identity_from_headers(request.headers)

    cookie = request.headers.get("Cookie", "")
    if not cookie or not AI4AUTH_VERIFY_URL:
        return _anonymous_identity()

    public_host = (
        AI4AUTH_PUBLIC_HOST
        or request.headers.get("X-Forwarded-Host", "").split(",")[0].strip()
        or request.headers.get("Host", "")
    )
    verify_headers = {"Cookie": cookie}
    if public_host:
        verify_headers["Host"] = public_host
        verify_headers["X-Original-URL"] = f"https://{public_host}{request.url.path}"

    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=False) as client:
            response = await client.get(AI4AUTH_VERIFY_URL, headers=verify_headers)
        if response.status_code == 200:
            return _identity_from_headers(response.headers)
    except httpx.HTTPError:
        pass

    return _anonymous_identity()


# Profili di prova impersonabili (allowlist). Solo un admin reale puo' agire
# come uno di questi e nessun altro username e' impersonabile, quindi non si
# possono leggere/scrivere dati di utenti reali. I dati creati durante le prove
# restano in DB sotto questi username. Speculare a VIEW_AS_ACCOUNTS nel frontend.
VIEW_AS_DEMO_ACCOUNTS = {
    "studente.demo": {"is_researcher": False, "groups": ["studenti"], "name": "Alice Bianchi"},
    "studente.demo2": {"is_researcher": False, "groups": ["studenti"], "name": "Marco Verdi"},
    "studente.demo3": {"is_researcher": False, "groups": ["studenti"], "name": "Sofia Romano"},
    "ricercatore.demo": {"is_researcher": True, "groups": ["researchers"], "name": "Dott. Ferrari"},
    "docente.demo": {"is_researcher": False, "groups": ["docenti"], "name": "Prof.ssa Neri"},
}


def _impersonated_demo_identity(username: str, auth_provider: str) -> dict:
    cfg = VIEW_AS_DEMO_ACCOUNTS[username]
    return {
        "email": f"{username}@anteprima.local",
        "username": username,
        "name": cfg.get("name", username),
        "groups": list(cfg["groups"]),
        "is_admin": False,
        "is_researcher": cfg["is_researcher"],
        "authenticated": True,
        "auth_provider": auth_provider,
    }


def _apply_view_as(identity: dict, request: Request) -> dict:
    """Se l'utente reale e' admin e indica un profilo di prova valido (header
    X-View-As o query param view_as), restituisce l'identita' impersonata.
    Altrimenti l'identita' invariata. Da usare ovunque serva che le prove (dati
    e interazioni) vengano attribuite al profilo di prova, non all'admin."""
    if identity.get("is_admin"):
        view_as = request.headers.get("X-View-As") or request.query_params.get("view_as")
        if view_as and view_as in VIEW_AS_DEMO_ACCOUNTS:
            return _impersonated_demo_identity(view_as, identity.get("auth_provider", AUTH_PROVIDER))
    return identity


async def get_identity_view_as(request: Request, identity: dict = Depends(get_identity)) -> dict:
    """Come get_identity ma applica l'anteprima profilo di prova. Usata dagli
    endpoint a identita' opzionale (chat) cosi' le interazioni di prova si
    salvano sotto il profilo di prova. /auth/me resta su get_identity (reale)."""
    return _apply_view_as(identity, request)


# Con una password temporanea si può solo cambiarla (o uscire): il resto
# dell'app resta chiuso finché la password non è stata scelta dall'utente.
_PASSWORD_CHANGE_PATHS = {"/institute-auth/change-password", "/institute-auth/logout", "/auth/me"}


async def get_current_user(request: Request, identity: dict = Depends(get_identity)) -> dict:
    if not identity["authenticated"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Non autenticato",
        )
    if identity.get("must_change_password") and request.url.path not in _PASSWORD_CHANGE_PATHS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="password_change_required",
        )
    return _apply_view_as(identity, request)


async def require_local_origin_for_admin(request: Request) -> None:
    """Con il fornitore locale le rotte admin valgono solo da origine `local`
    (ADR-0002 §2.7, F1-07): dal tunnel 403 prima di guardare la sessione."""
    from .request_origin import request_origin

    if local_provider_enabled() and not request_origin(request.headers).is_local:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Amministrazione disponibile solo sul PC del docente",
        )


async def get_current_active_admin(
    _local: None = Depends(require_local_origin_for_admin),
    identity: dict = Depends(get_current_user),
) -> dict:
    if not identity["is_admin"] and not identity.get("is_researcher"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accesso riservato ad amministratori e ricercatori",
        )
    return identity


def is_teacher(groups) -> bool:
    lowered = [str(g).lower() for g in groups or []]
    return any(marker in group for group in lowered for marker in TEACHER_GROUP_MARKERS)


def is_staff(identity: dict) -> bool:
    """Docente, ricercatore o admin: il ruolo dei piani e delle pagine di ricerca."""
    return bool(identity.get("is_admin") or identity.get("is_researcher") or is_teacher(identity.get("groups")))


async def get_current_plan_manager(identity: dict = Depends(get_current_user)) -> dict:
    """Admin, ricercatori e docenti: gestione piani di somministrazione.
    La visibilita' per-piano resta scopata in _visible_plan_query."""
    if not is_staff(identity):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accesso riservato ad amministratori, ricercatori e docenti",
        )
    return identity


async def get_current_catalog_editor(identity: dict = Depends(get_current_plan_manager)) -> dict:
    """Docenti, ricercatori e admin pubblicano i cataloghi didattici direttamente.

    Non estende il ruolo amministrativo: configurazione e strumenti psicometrici
    continuano a usare get_current_active_admin.
    """
    return identity
