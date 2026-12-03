"""#1087: students never receive the names or the list of their classmates.

Owner decision: the student sees only their own memberships and their own work.
Owners, co-teachers and administrators keep the participant list. The class
forum is the one documented exception (message authors stay visible) and is
verified elsewhere. Isolated synthetic Postgres schema, one test at a time.
"""
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, models
from backend.routes import assignments, class_access, class_meetings, class_paths, goals, groups
from backend.tests.artifact_database import artifact_session

STUDENT = {"username": "alice", "groups": ["studenti"], "is_admin": False,
           "is_researcher": False, "authenticated": True}
OWNER = {"username": "teacher", "groups": ["docenti"], "is_admin": False,
         "is_researcher": False, "authenticated": True}
CO_TEACHER = {"username": "coteacher", "groups": ["docenti"], "is_admin": False,
              "is_researcher": False, "authenticated": True}
ADMIN = {"username": "root", "groups": ["admins"], "is_admin": True,
         "is_researcher": False, "authenticated": True}


@pytest.fixture
def class_privacy():
    with artifact_session() as db:
        group = models.StudentGroup(code="GR-PRIV87", name="Classe riservata", owner_username="teacher")
        db.add(group)
        db.flush()
        db.add_all([
            models.GroupMembership(group_id=group.id, username="alice", joined_via="web"),
            models.GroupMembership(group_id=group.id, username="bob", joined_via="web"),
            models.GroupShare(group_id=group.id, shared_with_username="coteacher",
                              granted_by_username="teacher", role="co_teacher"),
            models.ClassPath(group_id=group.id, title="Percorso della classe", status="published",
                             created_by="teacher"),
            models.TeacherAssignment(author_username="teacher", author_name="Docente",
                                     group_id=group.id, group_name=group.name,
                                     source_kind="goal", source_id=1,
                                     snapshot={"title": "Attività"}, instructions="",
                                     request_id="privacy-assignment", request_hash="hash"),
            models.ClassMeeting(group_id=group.id, title="Incontro", starts_at=datetime(2026, 12, 10, 9, tzinfo=UTC),
                                kind="group", host_kind="teacher", mode="in_person", place="Aula",
                                organizer_username="teacher", manager_username="teacher"),
        ])
        db.commit()
        identity = dict(STUDENT)
        app = FastAPI()
        for module in (groups, class_access, class_paths, assignments, class_meetings, goals):
            app.include_router(module.router)
        app.dependency_overrides[database.get_db] = lambda: db
        app.dependency_overrides[auth.get_current_user] = lambda: identity
        with TestClient(app) as client:
            yield client, db, identity, group


def as_identity(identity: dict, who: dict) -> None:
    identity.clear()
    identity.update(who)


def test_student_cannot_read_the_class_participant_list(class_privacy):
    client, _, identity, group = class_privacy
    as_identity(identity, STUDENT)
    for url in (
        "/admin/groups",
        f"/admin/groups/{group.id}/students",
        f"/admin/groups/{group.id}/notes",
        f"/admin/groups/{group.id}/invitations",
        "/teacher/assignment-targets",
        f"/teacher/groups/{group.id}/settings",
        f"/teacher/groups/{group.id}/paths",
        f"/teacher/groups/{group.id}/meetings",
    ):
        assert client.get(url).status_code == 403, url


@pytest.mark.parametrize("member", ["teacher", "coteacher", "root"])
def test_owner_co_teacher_and_admin_still_see_participants(class_privacy, member):
    client, _, identity, group = class_privacy
    identity_for_member = {"teacher": OWNER, "coteacher": CO_TEACHER, "root": ADMIN}[member]
    as_identity(identity, identity_for_member)
    response = client.get(f"/admin/groups/{group.id}/students")
    assert response.status_code == 200, response.text
    assert {row["username"] for row in response.json()["students"]} == {"alice", "bob"}
    if member in {"teacher", "coteacher"}:
        targets = client.get("/teacher/assignment-targets").json()
        assert [row["username"] for row in targets[0]["participants"]] == ["alice", "bob"]

    as_identity(identity, STUDENT)
    for url in ("/user/groups", "/user/access", "/user/goal-groups", "/user/paths",
                "/user/assignments", "/user/meetings"):
        body = client.get(url).text
        assert "bob" not in body, url
    membership = client.get("/user/groups").json()
    assert [row["group_id"] for row in membership] == [group.id]
    for row in membership:
        assert "members" not in row and "members_count" not in row and "participants" not in row
    received = client.get("/user/assignments").json()
    assert received and "recipient_username" not in received[0] and "recipient_count" not in received[0]
    assert client.get("/user/meetings").json()[0]["title"] == "Incontro"
