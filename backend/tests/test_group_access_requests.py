"""Teacher access requests to a class (#1086).

A teacher who knows the class code asks the owner (or an admin); approval
creates the same co-teacher share as email invitations (#1072). Postgres
synthetic schema, no external services.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, models
from backend.request_context import RequestMethodMiddleware
from backend.routes import groups
from backend.tests.artifact_database import artifact_session

OWNER = dict(username="owner", email="owner@example.test", name="Owner",
             authenticated=True, is_admin=False, is_researcher=False, groups=["docenti"])
OTHER = dict(username="other", email="other@example.test", name="Other",
             authenticated=True, is_admin=False, is_researcher=False, groups=["docenti"])
ADMIN = dict(username="admin", email="admin@example.test", name="Admin",
             authenticated=True, is_admin=True, is_researcher=False, groups=["docenti", "admins"])


def _app(db, state):
    app = FastAPI()
    app.add_middleware(RequestMethodMiddleware)
    app.include_router(groups.router)
    app.dependency_overrides[database.get_db] = lambda: db
    app.dependency_overrides[auth.get_current_user] = lambda: dict(state["identity"])
    app.dependency_overrides[auth.get_current_plan_manager] = lambda: dict(state["identity"])
    return app


@pytest.fixture
def api():
    with artifact_session() as db:
        group = models.StudentGroup(name="Synthetic 1A", code="SYN-ACCESS-1A", owner_username="owner")
        other_group = models.StudentGroup(name="Synthetic 2B", code="SYN-ACCESS-2B", owner_username="other")
        db.add_all([group, other_group])
        db.flush()
        for username in ("owner", "other", "admin"):
            db.add(models.UserDisplayName(username=username, email=f"{username}@example.test",
                                          display_name=username.title()))
        db.commit()
        state = {"identity": dict(OTHER)}
        with TestClient(_app(db, state)) as client:
            yield client, db, state, group, other_group


def _as(state, identity):
    state["identity"] = dict(identity)


def test_teacher_requests_access_by_code_and_owner_approves(api):
    client, db, state, group, _ = api
    _as(state, OTHER)

    created = client.post("/teacher/group-access-requests", json={"code": group.code})
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "pending"
    assert body["group_name"] == group.name

    mine = client.get("/teacher/group-access-requests").json()
    assert [row["status"] for row in mine] == ["pending"]

    # A pending duplicate is refused.
    assert client.post("/teacher/group-access-requests", json={"code": group.code}).status_code == 409

    # Co-teachers cannot decide: owner-only guard.
    _as(state, OTHER)
    assert client.get(f"/admin/groups/{group.id}/access-requests").status_code == 404

    _as(state, OWNER)
    pending = client.get(f"/admin/groups/{group.id}/access-requests")
    assert pending.status_code == 200, pending.text
    rows = pending.json()
    assert len(rows) == 1
    assert rows[0]["requester_username"] == "other"
    assert rows[0]["requester_display_name"] == "Other"

    approved = client.post(f"/admin/groups/{group.id}/access-requests/{rows[0]['id']}/approve",
                           json={"role": "co_teacher"})
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["share"]["shared_with_username"] == "other"
    assert approved.json()["share"]["role"] == "co_teacher"

    # The class is now visible to the requester with the co-teacher role.
    _as(state, OTHER)
    listing = client.get("/admin/groups").json()
    mine_group = [row for row in listing if row["id"] == group.id]
    assert mine_group and mine_group[0]["my_role"] == "co_teacher"
    outcome = client.get("/teacher/group-access-requests").json()
    assert outcome[0]["status"] == "approved"
    assert outcome[0]["decided_by"] == "owner"


def test_rejection_is_visible_and_a_new_request_reopens_it(api):
    client, db, state, group, _ = api
    _as(state, OTHER)
    request_id = client.post("/teacher/group-access-requests", json={"code": group.code}).json()["id"]

    _as(state, ADMIN)
    rejected = client.post(f"/admin/groups/{group.id}/access-requests/{request_id}/reject")
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"
    # Nothing was shared.
    assert not db.query(models.GroupShare).filter_by(group_id=group.id).first()

    _as(state, OTHER)
    assert client.get("/teacher/group-access-requests").json()[0]["status"] == "rejected"
    reopened = client.post("/teacher/group-access-requests", json={"code": group.code})
    assert reopened.status_code == 201
    assert reopened.json()["id"] == request_id
    assert reopened.json()["status"] == "pending"

    # A decided request cannot be decided twice.
    _as(state, OWNER)
    assert client.post(f"/admin/groups/{group.id}/access-requests/{request_id}/reject").status_code == 200
    assert client.post(f"/admin/groups/{group.id}/access-requests/{request_id}/reject").status_code == 409


def test_unknown_own_or_already_shared_class_cannot_be_requested(api):
    client, db, state, group, other_group = api
    _as(state, OTHER)
    assert client.post("/teacher/group-access-requests", json={"code": "GR-NOPE"}).status_code == 404
    # Own class.
    assert client.post("/teacher/group-access-requests", json={"code": other_group.code}).status_code == 409
    # Already shared.
    db.add(models.GroupShare(group_id=group.id, shared_with_username="other",
                             granted_by_username="owner", role="tutor"))
    db.commit()
    assert client.post("/teacher/group-access-requests", json={"code": group.code}).status_code == 409


def test_only_owner_or_admin_lists_and_decides(api):
    client, db, state, group, _ = api
    _as(state, OTHER)
    request_id = client.post("/teacher/group-access-requests", json={"code": group.code}).json()["id"]
    # A different teacher cannot see or decide the request.
    state["identity"] = dict(OWNER, username="intruder")
    assert client.get(f"/admin/groups/{group.id}/access-requests").status_code == 404
    assert client.post(f"/admin/groups/{group.id}/access-requests/{request_id}/approve").status_code == 404
