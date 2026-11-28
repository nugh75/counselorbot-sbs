"""Add `local_sessions.is_admin` for the school-server institute admin (#208).

`create_all` does not add columns to tables that already exist. The flag lets a
local session carry the admin role on `COUNSELORBOT_PROFILE=school-server`,
where the teacher is not automatically admin. Idempotent, safe on every start.
"""
from sqlalchemy import inspect

from ..db_compat import add_column_if_missing


def migrate(engine):
    if not inspect(engine).has_table("local_sessions"):
        return
    with engine.begin() as conn:
        add_column_if_missing(conn, "local_sessions", "is_admin", "BOOLEAN NOT NULL", "false")
