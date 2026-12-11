"""Configurazione di prova della «Prova chat» (#1232, #1234).

Sull'istanza di test chi fa ricerca prova la chat dell'app con le stesse
configurazioni dei blocchi di simulazione: un modello provato (provider + model
+ ragionamento on/off) e le istruzioni di prova di `experimental_directives`.
La scelta vive nella sessione del browser e arriva in un solo header JSON,
`X-Research-Config`; il server la applica alla sola richiesta e non scrive nulla
nel DB (il runner delle simulazioni ne cambia preset e config, la pagina no).

L'header conta solo con `RESEARCH_PAGES` e `RESEARCH_ONLY` accesi e per
docenti, ricercatori e admin; non valido (modello non provato, chiave ignota,
JSON rotto) è ignorato per intero: la chat resta quella del counselor e del DB.

Fonti, rilette quando cambiano: la coda dei blocchi
(`conversazioni-simulate/queue.json` + `queue-archivio.json`) e le modifiche
misurate (`esperimenti/modifiche.json`), sotto `RESEARCH_DOCS_DIR`.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Optional

from fastapi import Depends, Request

from . import auth, experimental_directives
from .research_pages import (
    can_use_research_pages,
    research_docs_dir,
    research_only_enabled,
    research_pages_enabled,
)

logger = logging.getLogger(__name__)

HEADER = "X-Research-Config"
QUEUE_FILES = ("conversazioni-simulate/queue.json", "conversazioni-simulate/queue-archivio.json")
EXPERIMENTS_FILE = "esperimenti/modifiche.json"
STAGE_CHOICE_UI = "stage_choice_ui"
_REASONING = ("on", "off")
_MAX_HEADER = 2000


def known_keys() -> tuple[str, ...]:
    return (*experimental_directives.DIRECTIVES, *experimental_directives.SWITCHES)


@dataclass(frozen=True)
class SessionConfig:
    """Scelta valida per la sessione: `model` None = quello del counselor."""
    model: tuple[str, str, str] | None  # (provider, model, reasoning)
    directives: tuple[str, ...]


# --- Fonti --------------------------------------------------------------------

_cache: dict[str, tuple[float, Any]] = {}


def _read_json(relative: str) -> Any:
    """JSON sotto RESEARCH_DOCS_DIR, in cache finché il file non cambia; None se manca o è rotto."""
    path = research_docs_dir() / relative
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    key = str(path)
    cached = _cache.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("Prova chat: %s non leggibile: %s", path, exc)
        data = None
    _cache[key] = (mtime, data)
    return data


def _blocks() -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for relative in QUEUE_FILES:
        data = _read_json(relative)
        blocks = data.get("blocks") if isinstance(data, dict) else None
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict) or not block.get("model"):
                continue
            block_id = str(block.get("id") or "")
            if block_id and block_id in seen:
                continue
            seen.add(block_id)
            out.append(block)
    return out


def _model_key(block: dict) -> tuple[str, str, str] | None:
    provider = str(block.get("provider") or "ollama")
    model = str(block.get("model") or "")
    reasoning = str(block.get("reasoning") or "on")
    if not model or reasoning not in _REASONING:
        return None
    return provider, model, reasoning


def _model_row(key: tuple[str, str, str]) -> dict:
    return {"provider": key[0], "model": key[1], "reasoning": key[2]}


def tested_models() -> list[dict]:
    """Combinazioni provate nei blocchi, le più recenti e poi le più frequenti prima."""
    stats: dict[tuple[str, str, str], list] = {}
    for block in _blocks():
        key = _model_key(block)
        if key is None:
            continue
        row = stats.setdefault(key, [0, ""])
        row[0] += 1
        row[1] = max(row[1], str(block.get("updated") or ""))
    ordered = sorted(stats.items(), key=lambda item: (item[1][1], item[1][0]), reverse=True)
    return [{**_model_row(key), "blocks": count, "last": last or None} for key, (count, last) in ordered]


def _changes() -> list[dict]:
    data = _read_json(EXPERIMENTS_FILE)
    changes = data.get("modifiche") if isinstance(data, dict) else None
    return [item for item in changes if isinstance(item, dict)] if isinstance(changes, list) else []


def _outcome(change: dict) -> str | None:
    esito = change.get("esito")
    if isinstance(esito, dict):
        return esito.get("stato")
    return esito if isinstance(esito, str) else None


def _experiment_models(change: dict, blocks: list[dict]) -> list[dict]:
    """Modelli dei blocchi dell'esperimento: quelli che lo nominano o che scrivono nelle sue cartelle."""
    folders = {pair.get(side) for pair in change.get("coppie") or [] if isinstance(pair, dict)
               for side in ("prima", "dopo") if pair.get(side)}
    keys: list[tuple[str, str, str]] = []
    for block in blocks:
        out = str(block.get("out") or "").removeprefix("modelli/")
        if block.get("esperimento") != change.get("id") and out not in folders:
            continue
        key = _model_key(block)
        if key and key not in keys:
            keys.append(key)
    return [_model_row(key) for key in keys]


def catalog() -> dict:
    """Elenco per la pagina: modelli provati, istruzioni con i loro esperimenti, esperimenti."""
    blocks = _blocks()
    changes = _changes()
    keys = known_keys()
    experiments = []
    for change in changes:
        chiave = change.get("chiave")
        experiments.append({
            "id": change.get("id"),
            "title": change.get("titolo") or change.get("id"),
            "key": chiave if chiave in keys else None,
            "verdict": change.get("verdetto"),
            "outcome": _outcome(change),
            "models": _experiment_models(change, blocks),
        })
    directives = [
        {"key": key, "experiments": [
            {"id": exp["id"], "title": exp["title"], "verdict": exp["verdict"], "outcome": exp["outcome"]}
            for exp in experiments if exp["key"] == key
        ]}
        for key in keys
    ]
    return {"models": tested_models(), "directives": directives, "experiments": experiments}


# --- Header -------------------------------------------------------------------

def parse(raw: str | None) -> SessionConfig | None:
    """Header valido → scelta; altrimenti None (header ignorato per intero)."""
    if not raw or len(raw) > _MAX_HEADER:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    directives = data.get("directives", [])
    if not isinstance(directives, list) or not all(isinstance(key, str) for key in directives):
        return None
    keys = known_keys()
    if any(key not in keys for key in directives):
        return None
    model = None
    raw_model = data.get("model")
    if raw_model is not None:
        if not isinstance(raw_model, dict):
            return None
        wanted = (str(raw_model.get("provider") or ""), str(raw_model.get("model") or ""),
                  str(raw_model.get("reasoning") or ""))
        if not any((row["provider"], row["model"], row["reasoning"]) == wanted for row in tested_models()):
            return None
        model = wanted
    return SessionConfig(model=model, directives=tuple(key for key in keys if key in directives))


def instance_allows() -> bool:
    """Solo l'istanza di test: pagine di ricerca accese e interfaccia solo ricerca."""
    return research_pages_enabled() and research_only_enabled()


async def session_config(request: Request) -> SessionConfig | None:
    """Dipendenza delle rotte della chat: la scelta della Prova chat, o None (chat normale).

    Senza header o fuori dall'istanza di test esce subito, senza risolvere l'identità:
    in produzione le rotte pubbliche (testi della chat guidata) non fanno chiamate in più.
    """
    raw = request.headers.get(HEADER)
    if not raw or not instance_allows():
        return None
    identity = await auth.get_identity_view_as(request, await auth.get_identity(request))
    if not can_use_research_pages(identity):
        return None
    return parse(raw)


# Per le rotte: `research: SessionDependency = None`, così chi le chiama da Python
# (i test) ha None e non l'oggetto Depends.
SessionDependency = Annotated[Optional[SessionConfig], Depends(session_config)]


def apply_config(config: dict, chosen: SessionConfig | None) -> None:
    """Istruzioni scelte al posto di `experimental_directives` del DB, nel dict di questa richiesta.

    Come il runner: `stage_choice` porta con sé il selettore `stage_choice_ui`.
    """
    if chosen is None:
        return
    config[experimental_directives.CONFIG_KEY] = ",".join(chosen.directives)
    config[STAGE_CHOICE_UI] = "true" if "stage_choice" in chosen.directives else "false"
