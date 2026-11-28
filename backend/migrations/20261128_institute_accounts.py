"""Tabelle del fornitore «institute» (#209): account e link di reimpostazione.

`create_all` crea le tabelle nuove, ma la migrazione le rende esplicite e
idempotenti anche sulle installazioni esistenti; nessun dato viene toccato.
"""
from .. import models


def migrate(engine):
    models.InstituteAccount.__table__.create(bind=engine, checkfirst=True)
    models.InstitutePasswordReset.__table__.create(bind=engine, checkfirst=True)
