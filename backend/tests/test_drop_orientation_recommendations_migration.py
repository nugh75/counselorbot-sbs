"""The retired orientation recommendation table is dropped idempotently (#1053)."""
import os
import uuid
from importlib import import_module

import pytest
from sqlalchemy import create_engine, event, inspect, text


@pytest.mark.postgres_only
def test_drop_orientation_recommendations_is_idempotent():
    schema = "drop_orientation_" + uuid.uuid4().hex
    engine = create_engine(os.environ["DATABASE_URL"])

    @event.listens_for(engine, "connect")
    def scope(connection, _):
        with connection.cursor() as cursor:
            cursor.execute(f'SET search_path TO "{schema}"')
        connection.commit()

    with engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        conn.execute(text(
            "CREATE TABLE orientation_recommendations ("
            "id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, username VARCHAR NOT NULL)"
        ))
    try:
        migrate = import_module("backend.migrations.20261129_drop_orientation_recommendations").migrate
        migrate(engine)
        migrate(engine)
        assert not inspect(engine).has_table("orientation_recommendations")
    finally:
        with engine.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()
