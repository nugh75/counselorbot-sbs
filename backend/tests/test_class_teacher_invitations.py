"""Co-teacher email invitations and the fail-closed tutor role.

Tutor shares are read-only: they count only on GET/HEAD, so every write path
returns 404/403 without touching each route. Postgres synthetic schema.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, group_visibility, install_profile, models
from backend.request_context import reset_request_method, set_request_method
from backend.routes import (
    administration_plans,
    assignments,
    class_council,
    class_meetings,
    class_paths,
    forum,
    groups,
)
from backend.tests.artifact_database import artifact_session

TEACHER = dict(username="teacher", email="teacher@example.test", name="Teacher",
               authenticated=True, is_admin=False, is_researcher=False, groups=["docenti"])


def _app(db, state):
    app = FastAPI()
    from backend.request_context import RequestMethodMiddleware
    app.add_middleware(RequestMethodMiddleware)
    for module in (groups, forum, class_paths, class_meetings, assignments,
                   administration_plans, class_council):
        app.include_router(module.router)
    app.dependency_overrides[database.get_db] = lambda: db
    app.dependency_overrides[auth.get_current_user] = lambda: dict(state["identity"])
    app.dependency_overrides[auth.get_current_plan_manager] = lambda: dict(state["identity"])
    return app


@pytest.fixture
def api():
    with artifact_session() as db:
        group = models.StudentGroup(name="Synthetic 1A", code="SYN-ROLE-1A", owner_username="teacher")
        db.add(group)
        db.flush()
        db.add(models.GroupMembership(group_id=group.id, username="alice", joined_via="web"))
        db.add(models.QuestionnaireResult(session_id="s-alice", username="alice",
                                          questionnaire_type="QSA", scores={"C1": 5}))
        db.commit()
        state = {"identity": dict(TEACHER)}
        with TestClient(_app(db, state)) as client:
            yield client, db, state, group


def _share(client, group_id, username, role="tutor"):
    res = client.post(f"/admin/groups/{group_id}/shares",
                      json={"shared_with_username": username, "role": role})
    assert res.status_code == 200, res.text
    return res.json()


def _as(identity, username, email="", groups_=("docenti",)):
    identity.update(username=username, email=email, groups=list(groups_))


# --- Unit: the visibility filter itself is fail-closed -----------------------

def test_tutor_share_filter_by_method_and_context(api):
    client, db, state, group = api
    _share(client, group.id, "tutor1", "tutor")

    token = set_request_method("GET")
    try:
        assert group_visibility.has_group_share(db, group.id, "tutor1")
        assert group_visibility.group_role(db, {"username": "tutor1", "is_admin": False}, group) == "tutor"
    finally:
        reset_request_method(token)

    token = set_request_method("POST")
    try:
        assert not group_visibility.has_group_share(db, group.id, "tutor1")
    finally:
        reset_request_method(token)

    # No request context: fail-closed.
    assert not group_visibility.has_group_share(db, group.id, "tutor1")


# --- Tutor: read yes, write no ----------------------------------------------

def test_tutor_reads_class_students_results_noticing_plans_forum(api):
    client, db, state, group = api
    _share(client, group.id, "tutor1", "tutor")
    _as(state["identity"], "tutor1", "tutor1@example.test")

    listing = client.get("/admin/groups")
    assert listing.status_code == 200
    mine = [row for row in listing.json() if row["id"] == group.id]
    assert mine and mine[0]["my_role"] == "tutor"

    assert client.get(f"/admin/groups/{group.id}/students").status_code == 200
    result = db.query(models.QuestionnaireResult).filter_by(username="alice").one()
    assert client.get(
        f"/admin/groups/{group.id}/students/alice/results/{result.id}"
    ).status_code == 200
    assert client.get(f"/admin/groups/{group.id}/noticing").status_code == 200
    assert client.get(f"/teacher/groups/{group.id}/administrations").status_code == 200
    assert client.get(f"/groups/{group.id}/forum/topics").status_code == 200


def test_tutor_writes_are_rejected_across_modules(api):
    client, db, state, group = api
    _share(client, group.id, "tutor1", "tutor")
    _as(state["identity"], "tutor1", "tutor1@example.test")
    gid = group.id

    # Settings: editor query filters tutor out on PUT.
    assert client.put(f"/teacher/groups/{gid}/settings",
                      json={"revision": 1, "disabled_tool_keys": []}).status_code == 403
    # Invitations / shares / notes: POST hides the class from the tutor.
    assert client.post(f"/admin/groups/{gid}/invitations", json={"email": "x@example.test"}).status_code == 404
    assert client.post(f"/admin/groups/{gid}/shares", json={"shared_with_username": "x"}).status_code == 404
    assert client.post(f"/admin/groups/{gid}/notes",
                       json={"username": "alice", "text": "hi"}).status_code == 404
    # Assignments (managed group).
    assert client.post("/teacher/assignments", json={
        "source_kind": "goal", "source_id": 1, "group_id": gid,
        "request_id": "abcdefgh12", "language": "it",
    }).status_code == 404
    # Class paths (its own 403).
    assert client.post(f"/teacher/groups/{gid}/paths", json={"title": "P"}).status_code == 403
    # Meetings.
    assert client.post(f"/teacher/groups/{gid}/meetings", json={
        "title": "M", "mode": "in_person", "place": "Lab",
        "starts_at": "2026-01-01T10:00:00+00:00",
    }).status_code == 404
    # Forum new topic.
    assert client.post(f"/groups/{gid}/forum/topics",
                       json={"title": "T", "body": "B"}).status_code == 403
    # Co-teacher management is owner/admin only.
    assert client.get(f"/admin/groups/{gid}/teacher-invitations").status_code == 403


def test_co_teacher_keeps_full_rights(api):
    client, db, state, group = api
    _share(client, group.id, "coleague", "co_teacher")
    _as(state["identity"], "coleague", "coleague@example.test")

    assert client.get(f"/admin/groups/{group.id}/students").status_code == 200
    # A co-teacher may still invite students through the class link, as before.
    res = client.post(f"/admin/groups/{group.id}/invitations", json={"email": "student@example.test"})
    assert res.status_code == 201


# --- Teacher invitations ----------------------------------------------------

def test_pending_teacher_invitation_activates_only_on_matching_email(api):
    client, db, state, group = api
    url = f"/admin/groups/{group.id}/teacher-invitations"
    created = client.post(url, json={"email": "  New@Example.TEST ", "role": "tutor"})
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "invited" and body["role"] == "tutor"
    assert body["invitation"]["email"] == "new@example.test"
    assert client.post(f"{url}/{body['invitation']['id']}/sent").status_code == 200
    assert client.post(f"{url}/{body['invitation']['id']}/resend").status_code == 200
    assert [row["email"] for row in client.get(url).json()] == ["new@example.test"]

    # Wrong email: no share, invitation still pending.
    _as(state["identity"], "someone", "someone@example.test")
    assert client.get("/admin/groups").json() == []
    assert db.query(models.GroupShare).filter_by(shared_with_username="someone").count() == 0
    assert db.query(models.GroupInvitation).one().accepted_at is None

    # Matching email, different case: share created on first class-list load.
    _as(state["identity"], "newcolleague", "NEW@EXAMPLE.TEST")
    rows = client.get("/admin/groups").json()
    assert [(row["id"], row["my_role"]) for row in rows] == [(group.id, "tutor")]
    share = db.query(models.GroupShare).filter_by(group_id=group.id, shared_with_username="newcolleague").one()
    assert share.role == "tutor"
    assert db.query(models.GroupInvitation).one().accepted_username == "newcolleague"


def test_known_email_is_shared_immediately_and_never_enumerable(api):
    client, db, state, group = api
    db.add(models.UserDisplayName(username="known", display_name="Known", email="Known@Example.TEST"))
    db.commit()

    res = client.post(f"/admin/groups/{group.id}/teacher-invitations",
                      json={"email": "known@example.test", "role": "co_teacher"})
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "shared" and body["share"]["role"] == "co_teacher"
    assert db.query(models.GroupShare).filter_by(shared_with_username="known").one().role == "co_teacher"

    teachers = client.get(f"/admin/groups/{group.id}/co-teachers").json()
    assert teachers[0]["username"] == "known"
    assert teachers[0]["email"] == "Known@Example.TEST"
    # Unknown email: a normal invitation, not an error that reveals existence.
    assert client.post(f"/admin/groups/{group.id}/teacher-invitations",
                       json={"email": "nobody@example.test"}).json()["status"] == "invited"


def test_cancel_pending_teacher_invitation(api):
    client, db, state, group = api
    url = f"/admin/groups/{group.id}/teacher-invitations"
    iid = client.post(url, json={"email": "new@example.test"}).json()["invitation"]["id"]
    assert client.delete(f"{url}/{iid}").status_code == 200
    assert client.get(url).json() == []
    _as(state["identity"], "newcolleague", "new@example.test")
    assert client.get("/admin/groups").json() == []
    assert db.query(models.GroupShare).count() == 0


def test_owner_changes_share_role(api):
    client, db, state, group = api
    share = _share(client, group.id, "tutor1", "tutor")
    changed = client.put(f"/admin/groups/{group.id}/shares/{share['id']}", json={"role": "co_teacher"})
    assert changed.status_code == 200 and changed.json()["role"] == "co_teacher"
    assert db.get(models.GroupShare, share["id"]).role == "co_teacher"
    assert client.put(f"/admin/groups/{group.id}/shares/{share['id']}", json={"role": "nope"}).status_code == 400


def test_other_teacher_cannot_manage_teacher_invitations(api):
    client, db, state, group = api
    _as(state["identity"], "outsider", "outsider@example.test")
    url = f"/admin/groups/{group.id}/teacher-invitations"
    assert client.get(url).status_code == 404
    assert client.post(url, json={"email": "x@example.test"}).status_code == 404


# --- Class link origin ------------------------------------------------------

def test_share_link_origin_on_server_and_teacher_pc(api, monkeypatch):
    client, db, state, group = api
    monkeypatch.setenv("COUNSELORBOT_PUBLIC_ORIGIN", "")
    monkeypatch.setattr(install_profile, "PROFILE", "")
    server = client.get(f"/admin/groups/{group.id}/share-link",
                        headers={"X-Forwarded-Host": "evil.example"}).json()
    # No configured origin on a server: the browser origin is used, never headers.
    assert server["origin"] == "" and server["tunnel_required"] is False
    assert server["web_link"] == "" and "evil.example" not in str(server)

    monkeypatch.setattr(install_profile, "PROFILE", "teacher-pc")
    pc_no_tunnel = client.get(f"/admin/groups/{group.id}/share-link").json()
    assert pc_no_tunnel == {
        "group_id": group.id, "name": group.name, "code": group.code,
        "origin": "", "tunnel_required": True, "web_link": "",
    }

    monkeypatch.setenv("COUNSELORBOT_PUBLIC_ORIGIN", "https://tunnel.example.org/")
    pc = client.get(f"/admin/groups/{group.id}/share-link").json()
    assert pc["origin"] == "https://tunnel.example.org"
    assert pc["tunnel_required"] is True
    assert pc["web_link"] == f"https://tunnel.example.org/gruppo?g={group.code}"

    monkeypatch.setattr(install_profile, "PROFILE", "")
    public = client.get(f"/admin/groups/{group.id}/share-link").json()
    assert public["origin"] == "https://tunnel.example.org"
    assert public["tunnel_required"] is False
