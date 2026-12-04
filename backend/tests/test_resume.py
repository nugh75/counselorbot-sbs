"""Resume overview for «Primi passi / Riprendi il filo»: deterministic, private, read-only."""
from datetime import date, datetime, timedelta, timezone

import pytest

from backend import models
from backend.resume import build_resume
from backend.tests.artifact_database import artifact_session

WHO = "resume.student"


def _group(db, code, owner="teacher"):
    group = models.StudentGroup(code=code, name=code, owner_username=owner, is_active=True)
    db.add(group)
    db.flush()
    return group


def _base_rows(db):
    group = _group(db, "GR-RESUME")
    db.add(models.GroupMembership(group_id=group.id, username=WHO))
    return group


def test_a_student_without_any_use_has_not_started():
    with artifact_session() as db:
        _base_rows(db)
        db.commit()
        assert build_resume(db, WHO) == {"started": False, "items": []}


def test_every_listed_source_becomes_a_card_and_marks_started():
    with artifact_session() as db:
        group = _base_rows(db)
        future = datetime.now(timezone.utc) + timedelta(days=5)
        db.add(models.Instrument(code="QSA", is_active=True, target_audience="student", tool_category="assessment"))
        db.add_all([
            models.FrozenSession(username=WHO, session_id="frozen-1", questionnaire_type="QSA", data={}),
            models.IdeaMapRevision(username=WHO, session_id="idea-1", spec={"title": "Laboratorio"}),
            models.Tavolo(id="table-1", username=WHO, title="Tavolo aperto"),
            models.TeacherAssignment(
                author_username="teacher", author_name="Teacher", group_id=group.id, group_name=group.name,
                source_kind="goal", source_id=1, snapshot={"title": "Compito di classe"}, request_id="req-1",
                request_hash="hash"),
            models.PersonalGoal(username=WHO, title="Obiettivo", status="active", review_date="2020-01-01"),
        ])
        db.flush()
        assignment = db.query(models.TeacherAssignment).one()
        db.add(models.AssignmentLearningSettings(assignment_id=assignment.id, due_date=date(2026, 5, 1)))
        path = models.ClassPath(group_id=group.id, title="Percorso", status="published", created_by="teacher")
        db.add(path)
        db.flush()
        db.add(models.ClassPathStep(path_id=path.id, position=1, step_type="tool", tool_key="QSA", title="Primo passo"))
        db.add(models.ClassMeeting(
            group_id=group.id, title="Incontro", mode="in_person", kind="group", starts_at=future,
            organizer_username="teacher", manager_username="teacher", status="scheduled"))
        db.add(models.Log(username=WHO, action="personal_timeline_workspace", details={"workspace": {"timeline": {
            "title": "La mia linea", "events": [
                {"id": "e1", "title": "Colloquio", "tense": "future", "start_date": "2099-01-01"},
                {"id": "e2", "title": "Passato", "tense": "past", "start_date": "2000-01-01"},
            ]}}}))
        topic = models.ForumTopic(group_id=group.id, title="Discussione", body="Testo", author_username=WHO,
                                  author_display_name="Student", status="published")
        db.add(topic)
        db.flush()
        db.add(models.ForumPost(topic_id=topic.id, author_username="other", author_display_name="Other", body="Risposta"))
        db.commit()

        result = build_resume(db, WHO)
        assert result["started"] is True
        kinds = {item["kind"] for item in result["items"]}
        assert {"chat", "idea", "tavolo", "assignment", "class_path", "meeting", "timeline",
                "goal_review", "forum"} <= kinds
        assignment_item = next(item for item in result["items"] if item["kind"] == "assignment")
        assert assignment_item["status"] == "todo"
        assert assignment_item["due"] == "2026-05-01"
        assert next(item for item in result["items"] if item["kind"] == "goal_review")["status"] == "due"
        assert next(item for item in result["items"] if item["kind"] == "forum")["status"] == "unread"
        assert next(item for item in result["items"] if item["kind"] == "meeting")["status"] == "booked"


def test_completed_questionnaire_flips_the_name_even_without_cards():
    with artifact_session() as db:
        _base_rows(db)
        db.add(models.QuestionnaireResult(session_id="done", questionnaire_type="QSA", username=WHO))
        db.commit()
        result = build_resume(db, WHO)
        assert result["started"] is True
        assert result["items"] == []


def test_teacher_notes_and_other_people_are_never_included():
    with artifact_session() as db:
        group = _base_rows(db)
        other = _group(db, "GR-OTHER")
        other_student = "someone.else"
        db.add(models.GroupMembership(group_id=other.id, username=other_student))
        db.add(models.TeacherNote(group_id=group.id, username=WHO, author_username="teacher",
                                  text="NOTA PRIVATA DEL DOCENTE"))
        db.add(models.FrozenSession(username=other_student, session_id="other-frozen", questionnaire_type="QSA", data={}))
        db.add(models.PersonalGoal(username=other_student, title="Obiettivo altrui", status="active", review_date="2020-01-01"))
        db.add(models.TeacherAssignment(
            author_username="teacher", author_name="Teacher", group_id=other.id, group_name=other.name,
            source_kind="goal", source_id=1, snapshot={"title": "Compito altra classe"}, request_id="req-2",
            request_hash="hash"))
        path = models.ClassPath(group_id=other.id, title="Percorso altra classe", status="published", created_by="teacher")
        db.add(path)
        db.flush()
        db.add(models.ClassPathStep(path_id=path.id, position=1, step_type="tool", tool_key="QSA", title="Passo altrui"))
        db.commit()

        result = build_resume(db, WHO)
        assert result == {"started": False, "items": []}
        assert all("NOTA PRIVATA" not in str(item) for item in result["items"])


def test_class_path_steps_hide_automatic_evidence_and_unavailable_steps():
    with artifact_session() as db:
        group = _base_rows(db)
        db.add_all([
            models.Instrument(code="ZTPI", is_active=True, target_audience="student", tool_category="assessment"),
            models.Instrument(code="QSA", is_active=True, target_audience="student", tool_category="assessment"),
            models.ClassSettings(group_id=group.id, disabled_tool_keys=["QSA"], updated_by="teacher"),
        ])
        published = datetime(2026, 1, 1, tzinfo=timezone.utc)
        path = models.ClassPath(group_id=group.id, title="Percorso", status="published",
                                published_at=published, created_by="teacher")
        db.add(path)
        db.flush()
        db.add_all([
            models.ClassPathStep(path_id=path.id, position=1, step_type="tool", tool_key="ZTPI", title="Gia fatto"),
            models.ClassPathStep(path_id=path.id, position=2, step_type="tool", tool_key="QSA", title="Non disponibile"),
            models.ClassPathStep(path_id=path.id, position=3, step_type="guided_chat", tool_key="FUTURO", title="Da aprire"),
        ])
        db.add(models.QuestionnaireResult(
            session_id="ztpi-done", questionnaire_type="ZTPI", username=WHO,
            submitted_at=datetime(2026, 2, 1, tzinfo=timezone.utc),
        ))
        db.commit()

        items = [item for item in build_resume(db, WHO)["items"] if item["kind"] == "class_path"]
        titles = {item["title"] for item in items}
        assert "Gia fatto" not in titles
        assert "Non disponibile" not in titles
        assert "Da aprire" in titles
