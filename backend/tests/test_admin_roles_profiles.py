"""Ruoli admin per profilo di installazione (#208).

- `teacher-pc`: il docente e' anche admin (ADR-0002 §3.3).
- `school-server`: docente e studente NON sono admin; l'admin d'istituto e' una
  sessione locale con il flag admin, distinta dal docente.
- Console/ai4auth: l'admin resta separato dal docente (gruppi ai4auth).

Usa l'app reale senza lifespan e il database isolato di artifact_database.
"""
import hashlib
from contextlib import nullcontext

import pytest
from fastapi.testclient import TestClient

from backend import auth, database, install_profile, local_auth, models
from backend.main import app
from backend.shell_internal import SECRET_ENV
from backend.tests.artifact_database import artifact_session

SHELL_SECRET = "fixture-shell-secret"
FRONTEND_SECRET = "fixture-frontend-secret"
PROXY_SECRET = "fixture-proxy-secret"
LOCAL = {"X-CounselorBot-Origin": "local", "X-CounselorBot-Frontend-Secret": FRONTEND_SECRET}
ADMIN_ROUTES = ["/admin/config/env-status", "/admin/personal-api-policy"]


@pytest.fixture
def db():
    with artifact_session() as session:
        yield session


def _local_app(db, monkeypatch, profile):
    monkeypatch.setattr(install_profile, "PROFILE", profile)
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "local")
    monkeypatch.setenv(SECRET_ENV, SHELL_SECRET)
    monkeypatch.setenv("COUNSELORBOT_FRONTEND_SECRET", FRONTEND_SECRET)
    monkeypatch.setattr(local_auth, "_open_session", lambda: nullcontext(db))
    # Other suites leave auth overrides on the shared app: run with real auth only.
    previous = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[database.get_db] = lambda: db
    return TestClient(app, client=("127.0.0.1", 50000)), previous


@pytest.fixture
def teacher_pc(db, monkeypatch):
    client, previous = _local_app(db, monkeypatch, "teacher-pc")
    yield client
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


@pytest.fixture
def school_server(db, monkeypatch):
    client, previous = _local_app(db, monkeypatch, "school-server")
    yield client
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


@pytest.fixture
def console(db, monkeypatch):
    monkeypatch.setattr(install_profile, "PROFILE", "")
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "ai4auth")
    monkeypatch.setattr(auth, "AI4AUTH_VERIFY_URL", "")
    monkeypatch.setattr(auth, "FORWARD_AUTH_SHARED_SECRET", PROXY_SECRET)
    previous = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[database.get_db] = lambda: db
    yield TestClient(app, client=("127.0.0.1", 50000))
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


def _teacher_cookie(client):
    link = client.post("/internal/local-auth/teacher-link", headers={"X-CounselorBot-Shell-Secret": SHELL_SECRET})
    response = client.post("/local-auth/redeem", json={"token": link.json()["token"]}, headers=LOCAL)
    assert response.status_code == 204
    return response.cookies[local_auth.COOKIE_NAME]


def _student_cookie(db):
    group = models.StudentGroup(code="GR-208", name="3A", owner_username="docente")
    db.add(group)
    db.flush()
    now = local_auth._now()
    db.add(models.LocalStudent(
        username="s-208", pseudonym="Luna", group_id=group.id,
        personal_code_hash=hashlib.sha256(b"personal-code").hexdigest(),
        status="active", created_at=now, approved_at=now,
    ))
    db.commit()
    return local_auth.create_session(db, "s-208", "student")


def _admin_cookie(db):
    # L'admin d'istituto e' una sessione docente con il flag admin (#208).
    # Chi la crea sul server di scuola e' compito di #209/#212.
    return local_auth.create_session(db, "preside", "teacher", is_admin=True)


def _as(client, cookie):
    client.cookies.clear()
    if cookie:
        client.cookies.set(local_auth.COOKIE_NAME, cookie)
    return client


def _proxy(groups):
    return {"X-Forwarded-Auth-Secret": PROXY_SECRET, "Remote-User": "u-208", "Remote-Groups": groups}


@pytest.mark.parametrize("path", ADMIN_ROUTES)
def test_teacher_pc_teacher_is_the_admin(teacher_pc, path):
    me = _as(teacher_pc, _teacher_cookie(teacher_pc)).get("/auth/me", headers=LOCAL).json()
    assert me["is_admin"] is True and me["groups"] == ["docenti", "admins"]
    assert teacher_pc.get(path, headers=LOCAL).status_code == 200


@pytest.mark.parametrize("path", ADMIN_ROUTES)
def test_teacher_pc_student_is_forbidden(teacher_pc, db, path):
    assert _as(teacher_pc, _student_cookie(db)).get(path, headers=LOCAL).status_code == 403


def test_school_server_teacher_is_not_admin(school_server):
    cookie = _teacher_cookie(school_server)
    me = _as(school_server, cookie).get("/auth/me", headers=LOCAL).json()
    assert me["is_admin"] is False and me["groups"] == ["docenti"]


@pytest.mark.parametrize("path", ADMIN_ROUTES)
@pytest.mark.parametrize("who", ["teacher", "student", "admin"])
def test_school_server_admin_routes(school_server, db, path, who):
    cookie = {"teacher": lambda: _teacher_cookie(school_server),
              "student": lambda: _student_cookie(db),
              "admin": lambda: _admin_cookie(db)}[who]()
    expected = 200 if who == "admin" else 403
    assert _as(school_server, cookie).get(path, headers=LOCAL).status_code == expected


def test_school_server_institute_admin_identity(school_server, db):
    me = _as(school_server, _admin_cookie(db)).get("/auth/me", headers=LOCAL).json()
    assert me["username"] == "preside"
    assert me["is_admin"] is True and me["groups"] == ["docenti", "admins"]


@pytest.mark.parametrize("groups,expected", [("docenti", 403), ("studenti", 403), ("admins", 200)])
@pytest.mark.parametrize("path", ADMIN_ROUTES)
def test_console_admin_stays_separate_from_teacher(console, path, groups, expected):
    assert console.get(path, headers=_proxy(groups)).status_code == expected
