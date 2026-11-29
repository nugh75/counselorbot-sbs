"""Add `group_invitations.kind` (student | teacher) and `role` (co_teacher | tutor).

Student invitations keep the old behaviour through `kind='student'`; teacher
invitations carry the role of the share created on acceptance. Idempotent.
"""
from sqlalchemy import inspect, text

from ..db_compat import add_column_if_missing


def migrate(engine):
    if not inspect(engine).has_table("group_invitations"):
        return
    with engine.begin() as conn:
        add_column_if_missing(conn, "group_invitations", "kind", "VARCHAR(16) NOT NULL", "'student'")
        add_column_if_missing(conn, "group_invitations", "role", "VARCHAR(16) NOT NULL", "'co_teacher'")
        conn.execute(text("UPDATE group_invitations SET kind = 'student' WHERE kind IS NULL"))
        conn.execute(text("UPDATE group_invitations SET role = 'co_teacher' WHERE role IS NULL"))
