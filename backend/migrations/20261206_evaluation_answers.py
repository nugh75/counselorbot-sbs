"""Create `evaluation_answers` for the research evaluation page (#1140).

A new table, so `create_all` would create it on startup anyway; this migration
is idempotent and covers databases where the startup step is skipped.
"""
from .. import models


def migrate(engine):
    models.EvaluationAnswer.__table__.create(bind=engine, checkfirst=True)
