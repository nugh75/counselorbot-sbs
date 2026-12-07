"""Classifica dei modelli e documentazione dei test (#1141).

Tutto si legge da `RESEARCH_DOCS_DIR` a ogni richiesta, senza copie:

- classifica: `conversazioni-simulate/decisioni/classifica-righe.json`
  (`{rows, meta}`, scritto da `scripts/leaderboard_rows.py` nel repository delle
  chat simulate); a ogni riga si aggiunge `canale` (`local`/`api`/null), letto
  dai nomi delle trascrizioni della variante (`<strumento>-<canale>-<personaggio>`);
- documentazione: solo file `.md` e `.json` dentro la radice. Percorsi assoluti,
  `..`, file nascosti e link simbolici che escono dalla radice non si aprono.
"""
import json
import logging
import os
from pathlib import Path, PurePosixPath
from typing import Any

from .research_pages import research_docs_dir

logger = logging.getLogger(__name__)

LEADERBOARD_FILE = "conversazioni-simulate/decisioni/classifica-righe.json"
EXPERIMENTS_FILE = "esperimenti/modifiche.json"
DOC_SUFFIXES = (".md", ".json")
DOC_MAX_BYTES = 2_000_000
_CHANNELS = ("api", "local")

# Sezioni dell'indice, nell'ordine della pagina. Un file va nella prima sezione
# il cui prefisso combacia; quelli senza sezione finiscono nei resoconti.
DOC_SECTIONS = (
    ("experiments", ("esperimenti/",)),
    ("reports", ()),
    ("grid", ("griglia-valutazione-conversazioni.md",)),
    ("decisions", ("conversazioni-simulate/decisioni.md", "conversazioni-simulate/decisioni/")),
    ("chats", ("conversazioni-simulate/chat/",)),
)
_FALLBACK_SECTION = "reports"


class DocumentNotFound(LookupError):
    pass


def _root() -> Path:
    return research_docs_dir().resolve()


# --- Classifica -------------------------------------------------------------

def _variant_folder(row: dict) -> str | None:
    """Cartella della variante, con la convenzione delle chat simulate:
    `<modello>[-off][-lettura]`."""
    model = row.get("modello")
    if not isinstance(model, str) or not model or "/" in model or model.startswith("."):
        return None
    folder = model
    if row.get("ragionamento") == "off":
        folder += "-off"
    if row.get("lettura") in ("sì", "si", True):
        folder += "-lettura"
    return folder


def _row_channel(root: Path, row: dict) -> str | None:
    explicit = row.get("canale")
    if explicit in _CHANNELS:
        return explicit
    folder = _variant_folder(row)
    if folder is None:
        return None
    seen: set[str] = set()
    for base in ("conversazioni-simulate/modelli", "conversazioni-simulate/chat"):
        directory = root / base / folder
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            parts = path.stem.split("-")
            if len(parts) >= 3 and parts[1] in _CHANNELS:
                seen.add(parts[1])
    # Una variante con trascrizioni di entrambi i canali resta senza canale.
    return seen.pop() if len(seen) == 1 else None


def leaderboard() -> dict:
    """`{available, rows, instruments, meta, giri}`; `instruments` ripete le righe per strumento (confronti solo tra
    risposte allo stesso strumento); `giri` descrive i giri di prova con il loro avanzamento; `available: false`
    se il file manca o non è valido."""
    root = _root()
    path = root / LEADERBOARD_FILE
    empty = {"available": False, "rows": [], "instruments": {}, "meta": [], "giri": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty
    except (OSError, ValueError) as exc:
        logger.warning("Classifica non leggibile (%s): %s", path, exc)
        return empty
    rows = data.get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        logger.warning("Classifica senza righe: %s", path)
        return empty
    meta = data.get("meta")
    meta = [item for item in meta if isinstance(item, dict)] if isinstance(meta, list) else []
    clean = lambda items: [{**row, "canale": _row_channel(root, row)} for row in items if isinstance(row, dict)]
    by_instrument = data.get("strumenti")
    instruments = {
        str(name): clean(items) for name, items in by_instrument.items() if isinstance(items, list)
    } if isinstance(by_instrument, dict) else {}
    giri = data.get("giri")
    giri = [item for item in giri if isinstance(item, dict) and item.get("id")] if isinstance(giri, list) else []
    return {"available": True, "rows": clean(rows), "instruments": instruments, "meta": meta, "giri": giri}


# --- Documentazione ---------------------------------------------------------

def _section(relative: str) -> str:
    for key, prefixes in DOC_SECTIONS:
        if any(relative == prefix or (prefix.endswith("/") and relative.startswith(prefix)) for prefix in prefixes):
            return key
    return _FALLBACK_SECTION


def _title(path: Path) -> str:
    if path.suffix == ".md":
        try:
            with path.open(encoding="utf-8", errors="replace") as handle:
                for _ in range(20):
                    line = handle.readline()
                    if not line:
                        break
                    if line.startswith("# "):
                        return line[2:].strip()
        except OSError:
            pass
    return path.name


def _inside(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except (OSError, ValueError):
        return False


def _sort_key(relative: str) -> tuple:
    folder, _, name = relative.rpartition("/")
    # Il README apre la sua cartella; poi le sottocartelle e i file per nome.
    return (folder, name.lower() != "readme.md", name.lower())


def documents_index() -> dict:
    """Sezioni dell'indice: `{sections: [{key, documents: [{path, title, group}]}]}`.

    `group` è la sottocartella rispetto alla sezione ('' = in cima), così la
    pagina può raggruppare chat e decisioni per modello.
    """
    root = _root()
    found: dict[str, list[dict]] = {key: [] for key, _ in DOC_SECTIONS}
    if root.is_dir():
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(name for name in dirs if not name.startswith("."))
            for name in files:
                path = Path(current) / name
                if name.startswith(".") or path.suffix not in DOC_SUFFIXES or not _inside(root, path):
                    continue
                if not path.is_file():
                    continue
                relative = path.relative_to(root).as_posix()
                found[_section(relative)].append({"path": relative, "title": _title(path)})
    sections = []
    for key, prefixes in DOC_SECTIONS:
        documents = sorted(found[key], key=lambda item: _sort_key(item["path"]))
        base = next((prefix for prefix in prefixes if prefix.endswith("/")), "")
        for document in documents:
            path = document["path"]
            if path in prefixes:
                document["group"] = ""
            else:
                document["group"] = path[len(base):].rpartition("/")[0]
        sections.append({"key": key, "documents": documents})
    return {"sections": sections}


def resolve_document(relative: str) -> Path:
    """Percorso sicuro di un documento, o `DocumentNotFound`."""
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise DocumentNotFound(relative)
    pure = PurePosixPath(relative)
    if pure.is_absolute() or any(part in ("", ".", "..") or part.startswith(".") for part in pure.parts):
        raise DocumentNotFound(relative)
    if pure.suffix not in DOC_SUFFIXES:
        raise DocumentNotFound(relative)
    root = _root()
    candidate = root.joinpath(*pure.parts)
    if not _inside(root, candidate) or not candidate.resolve().is_file():
        raise DocumentNotFound(relative)
    if candidate.resolve().suffix not in DOC_SUFFIXES:
        raise DocumentNotFound(relative)
    return candidate.resolve()


def read_document(relative: str) -> dict[str, Any]:
    path = resolve_document(relative)
    if path.stat().st_size > DOC_MAX_BYTES:
        raise DocumentNotFound(relative)
    content = path.read_text(encoding="utf-8", errors="replace")
    kind = "json" if path.suffix == ".json" else "markdown"
    if kind == "json":
        try:
            content = json.dumps(json.loads(content), ensure_ascii=False, indent=2)
        except ValueError:
            pass
    return {"path": relative, "title": _title(path), "kind": kind, "content": content}


# --- Modifiche ---------------------------------------------------------------

def experiments() -> dict:
    """`{available, changes, meta}`: prima e dopo di ogni modifica al counselor (scripts/experiment_rows.py);
    `available: false` se il file manca o non è valido."""
    path = _root() / EXPERIMENTS_FILE
    empty = {"available": False, "changes": [], "meta": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty
    except (OSError, ValueError) as exc:
        logger.warning("Modifiche non leggibili (%s): %s", path, exc)
        return empty
    changes = data.get("modifiche") if isinstance(data, dict) else None
    if not isinstance(changes, list):
        logger.warning("Modifiche senza elenco: %s", path)
        return empty
    meta = data.get("meta")
    meta = [item for item in meta if isinstance(item, dict)] if isinstance(meta, list) else []
    return {
        "available": True,
        "changes": [item for item in changes if isinstance(item, dict)],
        "judge": data.get("giudice"),
        "version": data.get("versione_domande"),
        # Quando è stato rifatto il calcolo e quanta coda resta: la pagina non sembra ferma.
        "updated": data.get("aggiornato"),
        "minutes_per_block": data.get("minuti_per_blocco"),
        "queued_blocks": data.get("blocchi_in_coda"),
        "meta": meta,
    }
