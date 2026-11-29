"""Add `group_shares.role` (co_teacher | tutor).

Existing shares keep full rights: the column defaults to `co_teacher`. Tutor
shares count only on read-only requests (fail-closed, see request_context).
Idempotent, safe on every start.
"""
from sqlalchemy import inspect, text

from ..db_compat import add_column_if_missing


def migrate(engine):
    if not inspect(engine).has_table("group_shares"):
        return
    with engine.begin() as conn:
        add_column_if_missing(conn, "group_shares", "role", "VARCHAR(16) NOT NULL", "'co_teacher'")
        conn.execute(text("UPDATE group_shares SET role = 'co_teacher' WHERE role IS NULL"))
