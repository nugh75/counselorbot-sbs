"""Contesto implicito dei questionari dello studente per «Pensare al futuro».

I risultati non vengono riassunti: il counselor riceve i punteggi grezzi come
sfondo, per riconoscere punti di forza reali nello step «Mi riconosco?». Non
sono un verdetto e non vanno citati come sintesi.
"""
from __future__ import annotations

from . import models

INSTRUMENTS = ("QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP", "RIASEC")
MAX_CHARS = 1800


def implicit_questionnaire_context(db, username: str | None) -> str:
    if not username:
        return ""
    lines = []
    for code in INSTRUMENTS:
        row = (
            db.query(models.QuestionnaireResult)
            .filter(models.QuestionnaireResult.username == username,
                    models.QuestionnaireResult.questionnaire_type == code)
            .order_by(models.QuestionnaireResult.submitted_at.desc(), models.QuestionnaireResult.id.desc())
            .first()
        )
        if row is None or not row.scores:
            continue
        scores = ", ".join(f"{key}={value}" for key, value in sorted(row.scores.items()))
        date = row.submitted_at.date().isoformat() if row.submitted_at else ""
        lines.append(f"{code} ({date}): {scores}")
    if not lines:
        return ""
    return (
        "[IMPLICIT QUESTIONNAIRE DATA]\n"
        "The student's own questionnaire results, supplied as raw background. Use them only to recognise "
        "real strengths and to compare with the person's choices, never as a summary, a score to quote, a "
        "label or a verdict. Do not reproduce this block in the visible reply.\n"
        + "\n".join(lines)
    )[:MAX_CHARS]
