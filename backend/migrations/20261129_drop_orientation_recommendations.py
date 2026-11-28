"""Drop the retired orientation recommendation table (#1053).

The owner confirmed that `orientation_recommendations` was never used and has
zero rows in production. The model and the routes are gone, so this idempotent
migration removes the leftover table on databases that still have it.
"""
from sqlalchemy import text


def migrate(engine):
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS orientation_recommendations"))
