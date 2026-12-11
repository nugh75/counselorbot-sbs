"""Pagine di ricerca per docenti, ricercatori e admin (#1140, #1141).

Tutto il router passa da `require_research_pages`: con `RESEARCH_PAGES`
spento o un ruolo non ammesso ogni rotta risponde 404. Ognuno legge e scrive
solo le proprie risposte.
"""
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import research_evaluations as evaluations
from .. import research_library as library
from .. import research_playground as playground
from .. import research_user_evaluations as user_evaluations
from ..database import get_db
from ..research_pages import RESEARCH_SECTIONS, require_research_pages, research_only_enabled

router = APIRouter(prefix="/research", tags=["research"], dependencies=[Depends(require_research_pages)])


@router.get("")
def research_sections():
    """Sezioni del menu «Ricerca» visibili a chi chiama (404 se nessuna).

    `only`: l'istanza serve solo la ricerca, il frontend porta ogni altra
    pagina a /ricerca e il menu mostra solo queste sezioni."""
    return {"sections": list(RESEARCH_SECTIONS), "only": research_only_enabled()}


@router.get("/playground")
def playground_catalog():
    """Prova chat (#1234): modelli provati nei blocchi, istruzioni di prova ed esperimenti.

    Sola lettura dai file di RESEARCH_DOCS_DIR; nessun dato dei preset del DB."""
    return playground.catalog()


@router.get("/evaluations")
def list_evaluations(identity: dict = Depends(require_research_pages), db: Session = Depends(get_db)):
    return evaluations.task_summaries(db, identity["username"])


def _task_or_404(task_id: str) -> dict:
    task = evaluations.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Prova non trovata")
    return task


@router.get("/evaluations/{task_id}")
def get_evaluation(task_id: str, identity: dict = Depends(require_research_pages), db: Session = Depends(get_db)):
    return evaluations.task_detail(db, _task_or_404(task_id), identity["username"])


@router.put("/evaluations/{task_id}/{case_id}")
def save_evaluation_answer(
    task_id: str,
    case_id: str,
    payload: Any = Body(...),
    identity: dict = Depends(require_research_pages),
    db: Session = Depends(get_db),
):
    task = _task_or_404(task_id)
    case = next((case for case in task["cases"] if case["id"] == case_id), None)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso non trovato")
    try:
        cleaned = evaluations.clean_payload(task, case, payload)
    except evaluations.InvalidAnswer as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    row = evaluations.save_answer(db, task_id, case_id, identity["username"], cleaned)
    return {"case_id": row.case_id, "payload": row.payload, "updated_at": row.updated_at.isoformat()}


@router.get("/evaluations/{task_id}/calibration")
def get_evaluation_calibration(task_id: str, identity: dict = Depends(require_research_pages), db: Session = Depends(get_db)):
    """Accordo anonimo umani <-> giudice, sbloccato solo dopo aver completato la prova."""
    task = _task_or_404(task_id)
    if task.get("source") == "user":
        raise HTTPException(status_code=404, detail="Taratura non prevista")
    return evaluations.calibration_summary(db, task, identity["username"])


@router.get("/user-chat-scores")
def get_user_chat_scores(db: Session = Depends(get_db)):
    """Giudizi umani aggregati sui soli estratti di chat utenti pubblicati."""
    if user_evaluations.private_dir() is None:
        raise HTTPException(status_code=404, detail="Not Found")
    tasks = [task for task in evaluations.load_tasks() if task.get("source") == "user"]
    return user_evaluations.scores(db, tasks)


@router.get("/leaderboard")
def get_leaderboard():
    """Classifica dei modelli (#1141); `available: false` se il file manca."""
    return library.leaderboard()


@router.get("/experiments")
def get_experiments():
    """Prima e dopo di ogni modifica al counselor; `available: false` se il file manca."""
    return library.experiments()


@router.get("/chats")
def get_chats():
    """Indice filtrabile delle chat simulate."""
    return library.chats_index()


@router.get("/chats/detail")
def get_chat_detail(folder: str, file: str):
    """Dettaglio di una chat simulata con etichette e log per turno."""
    try:
        return library.chat_detail(folder, file)
    except library.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Chat non trovata") from exc


@router.get("/docs")
def list_documents():
    return library.documents_index()


@router.get("/docs/file")
def get_document(path: str):
    try:
        return library.read_document(path)
    except library.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Documento non trovato") from exc
