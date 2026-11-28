"""Profilo di installazione `COUNSELORBOT_PROFILE` (ADR-0001, F1-07).

`teacher-pc` (app docente) disattiva le funzioni di laboratorio escluse in
Fase 1: Prompt Lab, Telegram, Console sync, helper ChatGPT, Piper.
Le loro rotte rispondono 404 e i loro worker non partono; il codice resta
nella madre.

`school-server` (#208) e' il server di scuola senza Console: come sul PC il
docente usa l'auth locale, ma non e' amministratore; l'admin d'istituto e' un
ruolo distinto (fornitore «institute»: #209/#212).
"""
import os

from fastapi import HTTPException, status

TEACHER_PC = "teacher-pc"
SCHOOL_SERVER = "school-server"
PROFILE = os.environ.get("COUNSELORBOT_PROFILE", "").strip().lower()


def teacher_pc() -> bool:
    return PROFILE == TEACHER_PC


def school_server() -> bool:
    return PROFILE == SCHOOL_SERVER


def require_lab_features():
    """Dipendenza delle rotte di laboratorio: 404 sul profilo teacher-pc."""
    if teacher_pc():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
