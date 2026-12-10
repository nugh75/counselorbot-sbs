"""Fornitore «institute» del server di scuola (#209).

Copre login e ruoli dei tre account d'istituto, 403 sulle rotte admin per
docente e studente, rate limit per IP e username, reset con password
temporanea e con link monouso, disattivazione e CLI `create-admin`.

Usa l'app reale senza lifespan e il database isolato di artifact_database.
"""
import hashlib
import os
import subprocess
import sys
import uuid
from contextlib import nullcontext
from datetime import timedelta
from urllib.parse import urlsplit, urlunsplit

import pytest
from fastapi.testclient import TestClient

from backend import auth, database, institute_auth, install_profile, local_auth, models
from backend.main import app
from backend.shell_internal import SECRET_ENV
from backend.tests.artifact_database import artifact_session

FRONTEND_SECRET = "fixture-frontend-secret"
ADMIN_ROUTES = ["/admin/config/env-status", "/admin/personal-api-policy"]
PASSWORD = "password-iniziale"


@pytest.fixture
def db():
    with artifact_session() as session:
        yield session


@pytest.fixture
def institute(db, monkeypatch):
    monkeypatch.setattr(install_profile, "PROFILE", "school-server")
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "institute")
    monkeypatch.setattr(auth, "FORWARD_AUTH_SHARED_SECRET", "")
    monkeypatch.setenv(SECRET_ENV, "fixture-shell-secret")
    monkeypatch.setenv("COUNSELORBOT_FRONTEND_SECRET", FRONTEND_SECRET)
    monkeypatch.setattr(local_auth, "_open_session", lambda: nullcontext(db))
    institute_auth.limiter.reset()
    previous = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[database.get_db] = lambda: db
    yield TestClient(app, client=("127.0.0.1", 50000))
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


def _account(db, username, role, password=PASSWORD, active=True, must_change=False):
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    account = models.InstituteAccount(
        username=username,
        password_hash=auth.get_password_hash(password),
        role=role,
        is_active=active,
        must_change_password=must_change,
        created_at=now,
        updated_at=now,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def _login(client, username, password=PASSWORD):
    client.cookies.clear()
    return client.post("/institute-auth/login", json={"username": username, "password": password})


def _use_session(client, token):
    # httpx >=0.29 keeps the server-set cookie (domain testserver.local) and adds
    # a second one for the default empty domain, so a bare cookies.set no longer
    # replaces the active session. Clear first, then set the one cookie to send.
    client.cookies.clear()
    client.cookies.set(local_auth.COOKIE_NAME, token)


def _me(client):
    return client.get("/auth/me").json()


def _as_admin(client, db):
    _account(db, "preside", "institute_admin")
    assert _login(client, "preside").status_code == 200
    return client


def test_login_roles_and_admin_route_matrix(institute, db):
    _account(db, "preside", "institute_admin")
    _account(db, "prof-rossi", "teacher")
    _account(db, "studente-1", "student")

    for path in ADMIN_ROUTES:
        assert _login(institute, "preside").status_code == 200
        assert institute.get(path).status_code == 200
        assert _login(institute, "prof-rossi").status_code == 200
        assert institute.get(path).status_code == 403
        assert _login(institute, "studente-1").status_code == 200
        assert institute.get(path).status_code == 403

    assert _login(institute, "prof-rossi").json()["role"] == "teacher"
    assert _me(institute)["groups"] == ["docenti"]
    assert _me(institute)["is_admin"] is False
    assert _login(institute, "studente-1").json()["role"] == "student"
    assert _me(institute)["groups"] == ["studenti"]


def test_disabled_account_and_wrong_password_are_generic(institute, db):
    _account(db, "spento", "teacher", active=False)
    assert _login(institute, "spento").status_code == 401
    _account(db, "attivo", "teacher")
    response = _login(institute, "attivo", "sbagliata")
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid_credentials"


def test_session_revocation_and_deactivation(institute, db):
    _account(db, "prof-verdi", "teacher")
    assert _login(institute, "prof-verdi").status_code == 200
    assert _me(institute)["authenticated"] is True
    account = db.query(models.InstituteAccount).filter_by(username="prof-verdi").one()
    account.is_active = False
    db.commit()
    assert _me(institute)["authenticated"] is False


def test_rate_limit_per_ip(institute, db, monkeypatch):
    _account(db, "prof-blu", "teacher")
    monkeypatch.setattr(institute_auth.limiter, "IP_LIMIT", 2)
    monkeypatch.setattr(institute_auth.limiter, "USER_LIMIT", 100)
    assert _login(institute, "prof-blu", "no").status_code == 401
    assert _login(institute, "prof-blu", "no").status_code == 401
    response = _login(institute, "prof-blu", "no")
    assert response.status_code == 429
    assert response.headers["retry-after"]


def test_rate_limit_per_username(institute, db, monkeypatch):
    _account(db, "prof-giallo", "teacher")
    monkeypatch.setattr(institute_auth.limiter, "IP_LIMIT", 100)
    monkeypatch.setattr(institute_auth.limiter, "USER_LIMIT", 2)
    monkeypatch.setattr(institute_auth.limiter, "USER_LOCK_AFTER", 2)
    assert _login(institute, "prof-giallo", "no").status_code == 401
    assert _login(institute, "prof-giallo", "no").status_code == 401
    assert _login(institute, "prof-giallo", "no").status_code == 429


def test_admin_creates_teacher_and_student_without_leaking_passwords(institute, db):
    _as_admin(institute, db)
    created = institute.post("/institute-admin/users", json={
        "username": "prof-neri", "role": "teacher", "temporary_password": "temp-password",
    })
    assert created.status_code == 201
    assert "temp-password" not in created.text and "password_hash" not in created.text
    assert created.json()["must_change_password"] is True

    student = institute.post("/institute-admin/users", json={
        "username": "student-neri", "role": "student", "temporary_password": "temp-password",
    })
    assert student.status_code == 201
    assert institute.post("/institute-admin/users", json={
        "username": "student-neri", "role": "student", "temporary_password": "temp-password",
    }).status_code == 409

    assert _login(institute, "prof-neri", "temp-password").json()["must_change_password"] is True
    # La password temporanea obbliga al cambio: admin e altre rotte restano chiuse.
    assert institute.get(ADMIN_ROUTES[0]).status_code == 403
    assert institute.post("/institute-auth/change-password", json={
        "current_password": "temp-password", "new_password": "nuova-password",
    }).status_code == 204
    assert _me(institute)["must_change_password"] is False
    assert _me(institute)["is_admin"] is False


def test_admin_updates_role_and_deactivates(institute, db):
    _as_admin(institute, db)
    account = _account(db, "prof-da-cambiare", "student")
    response = institute.patch(f"/institute-admin/users/{account.id}", json={"role": "teacher"})
    assert response.status_code == 200 and response.json()["role"] == "teacher"
    assert _login(institute, "prof-da-cambiare").status_code == 200
    prof_cookie = institute.cookies.get(local_auth.COOKIE_NAME)
    assert _login(institute, "preside").status_code == 200
    assert institute.patch(f"/institute-admin/users/{account.id}", json={"is_active": False}).status_code == 200
    _use_session(institute, prof_cookie)
    assert _me(institute)["authenticated"] is False
    assert _login(institute, "prof-da-cambiare").status_code == 401


def test_reset_with_temporary_password_forces_change(institute, db):
    _as_admin(institute, db)
    account = _account(db, "prof-reset", "teacher")
    response = institute.post(f"/institute-admin/users/{account.id}/reset-password", json={
        "temporary_password": "reset-temp",
    })
    assert response.status_code == 200 and response.json()["mode"] == "temporary_password"
    assert _login(institute, "prof-reset", PASSWORD).status_code == 401
    assert _login(institute, "prof-reset", "reset-temp").json()["must_change_password"] is True


def test_reset_link_is_single_use_and_expires(institute, db):
    _as_admin(institute, db)
    account = _account(db, "prof-link", "teacher")
    response = institute.post(f"/institute-admin/users/{account.id}/reset-password", json={})
    assert response.status_code == 200 and response.json()["mode"] == "link"
    token = response.json()["link"].split("#t=", 1)[1]

    assert institute.post("/institute-auth/reset", json={
        "token": token, "new_password": "password-nuova",
    }).status_code == 204
    assert _login(institute, "prof-link", "password-nuova").status_code == 200
    # Riusato: rifiutato.
    assert institute.post("/institute-auth/reset", json={
        "token": token, "new_password": "password-altra",
    }).status_code == 400

    assert _login(institute, "preside").status_code == 200
    second = institute.post(f"/institute-admin/users/{account.id}/reset-password", json={})
    stale = second.json()["link"].split("#t=", 1)[1]
    row = db.query(models.InstitutePasswordReset).filter(
        models.InstitutePasswordReset.token_hash == hashlib.sha256(stale.encode()).hexdigest()
    ).one()
    row.expires_at = local_auth._now() - timedelta(seconds=1)
    db.commit()
    assert institute.post("/institute-auth/reset", json={
        "token": stale, "new_password": "password-altra",
    }).status_code == 400


def test_change_password_revokes_other_sessions_but_keeps_current(institute, db):
    _account(db, "prof-sessioni", "teacher")
    assert _login(institute, "prof-sessioni").status_code == 200
    other = institute.cookies.get(local_auth.COOKIE_NAME)
    assert _login(institute, "prof-sessioni").status_code == 200
    current = institute.cookies.get(local_auth.COOKIE_NAME)
    assert other != current

    assert institute.post("/institute-auth/change-password", json={
        "current_password": PASSWORD, "new_password": "password-nuova",
    }).status_code == 204
    assert _me(institute)["authenticated"] is True
    _use_session(institute, other)
    assert _me(institute)["authenticated"] is False


def test_password_change_consumes_pending_reset_links(institute, db):
    _as_admin(institute, db)
    account = _account(db, "prof-link-pendente", "teacher")
    response = institute.post(f"/institute-admin/users/{account.id}/reset-password", json={})
    token = response.json()["link"].split("#t=", 1)[1]

    assert _login(institute, "prof-link-pendente").status_code == 200
    assert institute.post("/institute-auth/change-password", json={
        "current_password": PASSWORD, "new_password": "password-nuova",
    }).status_code == 204
    assert institute.post("/institute-auth/reset", json={
        "token": token, "new_password": "password-altra",
    }).status_code == 400


def test_login_verifies_dummy_hash_for_unknown_user(institute, db, monkeypatch):
    calls = []
    real_verify = auth.verify_password

    def spy(password, hashed):
        calls.append(hashed)
        return real_verify(password, hashed)

    monkeypatch.setattr(auth, "verify_password", spy)
    assert _login(institute, "non-esiste").status_code == 401
    assert calls == [institute_auth._DUMMY_PASSWORD_HASH]


def test_institute_routes_are_404_without_the_provider(institute, monkeypatch):
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "ai4auth")
    assert institute.post("/institute-auth/login", json={
        "username": "x", "password": "y",
    }).status_code == 404


@pytest.mark.parametrize("profile", ["", "teacher-pc", "console"])
def test_institute_provider_requires_school_server(profile):
    env = {
        **os.environ,
        "AUTH_PROVIDER": "institute",
        "COUNSELORBOT_PROFILE": profile,
        "PYTHONPATH": os.getcwd(),
    }
    result = subprocess.run(
        [sys.executable, "-c", "import backend.auth"],
        cwd=os.getcwd(), env=env, capture_output=True, text=True,
    )
    assert result.returncode != 0
    if profile == "teacher-pc":
        assert "requires AUTH_PROVIDER=local" in result.stderr
    else:
        assert "requires COUNSELORBOT_PROFILE=school-server" in result.stderr


def test_create_admin_cli_reads_password_from_stdin():
    parsed = urlsplit(os.environ["DATABASE_URL"])
    test_url = urlunsplit((parsed.scheme, parsed.netloc, "/counselorbot_test", parsed.query, parsed.fragment))
    username = "cli-" + uuid.uuid4().hex[:10]
    env = {
        **os.environ,
        "AUTH_PROVIDER": "institute",
        "COUNSELORBOT_PROFILE": "school-server",
        "DATABASE_URL": test_url,
        "PYTHONPATH": os.getcwd(),
    }
    try:
        result = subprocess.run(
            [sys.executable, "-m", "backend.manage", "create-admin", "--username", username],
            input="cli-password\n", cwd=os.getcwd(), env=env, capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
        assert "cli-password" not in result.stdout and "cli-password" not in result.stderr

        import psycopg2

        connection = psycopg2.connect(test_url)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT role, must_change_password, password_hash FROM institute_accounts WHERE username = %s",
                    (username,),
                )
                role, must_change, password_hash = cursor.fetchone()
                assert role == "institute_admin" and must_change is False
                assert auth.verify_password("cli-password", password_hash)
                cursor.execute("DELETE FROM institute_accounts WHERE username = %s", (username,))
            connection.commit()
        finally:
            connection.close()
    finally:
        pass
