"""Cancello delle pagine di ricerca (#1140, #1141).

Le pagine «Ricerca» (Valutazioni, poi Classifica e Documentazione) esistono
solo con `RESEARCH_PAGES=true`, acceso nell'istanza di test e spento di
default, e solo per docenti, ricercatori e admin. In ogni altro caso le rotte
rispondono 404, come se non esistessero, e il menu le nasconde.

Una nuova pagina aggiunge la sua chiave a `RESEARCH_SECTIONS` e usa
`require_research_pages` come dipendenza del router.
"""
import os
from pathlib import Path

from fastapi import Depends, HTTPException, Request, status

from . import auth

# Sezioni del menu «Ricerca», nell'ordine in cui il frontend le mostra.
# `playground` («Prova chat», #1232) apre la chat dell'app dall'istanza di test:
# nessuna rotta sua, riusa le API della chat.
RESEARCH_SECTIONS = ("home", "leaderboard", "experiments", "chats", "evaluations", "docs", "playground")

_TRUE = {"1", "true", "yes", "on"}
_REPO_ROOT = Path(__file__).resolve().parent.parent


def research_pages_enabled() -> bool:
    """Letto a ogni richiesta: cambia con il riavvio, senza ricostruire."""
    return os.environ.get("RESEARCH_PAGES", "").strip().lower() in _TRUE


def research_only_enabled() -> bool:
    """`RESEARCH_ONLY=true` (istanza di test): l'interfaccia mostra solo la ricerca."""
    return os.environ.get("RESEARCH_ONLY", "").strip().lower() in _TRUE


def research_docs_dir() -> Path:
    """Radice dei documenti di ricerca (diario esperimenti, report)."""
    configured = os.environ.get("RESEARCH_DOCS_DIR", "").strip()
    return Path(configured) if configured else _REPO_ROOT / "docs" / "audit"


def can_use_research_pages(identity: dict) -> bool:
    return bool(identity.get("authenticated")) and auth.is_staff(identity)


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")


async def require_research_pages(request: Request, identity: dict = Depends(auth.get_identity)) -> dict:
    """Identità effettiva (anteprima ruoli compresa) di chi può vedere la ricerca; 404 altrimenti."""
    if not research_pages_enabled() or not identity.get("authenticated"):
        raise _not_found()
    identity = await auth.get_current_user(request, identity)
    if not can_use_research_pages(identity):
        raise _not_found()
    return identity
