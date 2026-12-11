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
V3_PROVISIONAL_FILE = "conversazioni-simulate/decisioni/griglia-v3-provvisoria.json"
EXPERIMENTS_FILE = "esperimenti/modifiche.json"
CHAT_INDEX_FILE = "conversazioni-simulate/decisioni/chat-indice.json"
DOC_SUFFIXES = (".md", ".json")
DOC_MAX_BYTES = 2_000_000
_CHANNELS = ("api", "local")
_INVERTED_FACTORS = {
    "QSA": {"C3", "C6", "A1", "A4", "A5", "A7"},
    "QSAR": {"C4r", "A1r"},
    "QPCC": {"A1", "A2", "A3"},
    "ZTPI": {"T1", "T4"},
}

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

def _safe_folder(value: Any) -> str | None:
    if not isinstance(value, str) or not value or "/" in value or "\\" in value or "\x00" in value or value.startswith("."):
        return None
    return value


def _variant_folder(row: dict) -> str | None:
    """Cartella della variante, con la convenzione delle chat simulate:
    `<modello>[-off][-lettura]`."""
    model = _safe_folder(row.get("modello"))
    if model is None:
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
    candidates = []
    for candidate in (_safe_folder(row.get("cartella")), _variant_folder(row)):
        if candidate and candidate not in candidates:
            candidates.append(candidate)
    if not candidates:
        return None
    seen: set[str] = set()
    for folder in candidates:
        for base in ("conversazioni-simulate/modelli", "conversazioni-simulate/chat"):
            directory = root / base / folder
            if not directory.is_dir():
                continue
            for path in directory.iterdir():
                parts = path.stem.split("-")
                if len(parts) >= 3 and parts[1] in _CHANNELS:
                    seen.add(parts[1])
        if seen:
            break
    # Una variante con trascrizioni di entrambi i canali resta senza canale.
    return seen.pop() if len(seen) == 1 else None


def leaderboard() -> dict:
    """`{available, rows, instruments, meta, giri, v3_stato}`; `instruments` ripete le righe per strumento
    (confronti solo tra risposte allo stesso strumento); `giri` descrive i giri di prova con il loro
    avanzamento; `available: false` se il file manca o non è valido."""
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
    v3_stato = data.get("v3_stato") if isinstance(data.get("v3_stato"), dict) else None
    provisional = None
    if not (v3_stato or {}).get("tarata"):
        try:
            candidate = json.loads((root / V3_PROVISIONAL_FILE).read_text(encoding="utf-8"))
            if isinstance(candidate, dict) and isinstance(candidate.get("varianti"), dict):
                provisional = candidate
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            logger.warning("Griglia v3 provvisoria non leggibile")
    return {
        "available": True,
        "rows": clean(rows),
        "instruments": instruments,
        "meta": meta,
        "giri": giri,
        **({"v3_stato": v3_stato} if v3_stato is not None else {}),
        **({"v3_provvisoria": provisional} if provisional is not None else {}),
    }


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
    storia_giri = [item for item in (data.get("storia_giri") or []) if isinstance(item, dict)]
    discarded = [item for item in (data.get("scartati") or []) if isinstance(item, dict)]
    return {
        "available": True,
        "changes": [item for item in changes if isinstance(item, dict)],
        "judge": data.get("giudice"),
        "version": data.get("versione_domande"),
        # Quando è stato rifatto il calcolo e quanta coda resta: la pagina non sembra ferma.
        "updated": data.get("aggiornato"),
        "minutes_per_block": data.get("minuti_per_blocco"),
        "queued_blocks": data.get("blocchi_in_coda"),
        # Unica stima di fine (experiment_rows.py): il sito la mostra così com'è, senza ricalcolarla.
        "end": data.get("fine_prevista") if isinstance(data.get("fine_prevista"), dict) else None,
        "data_from": data.get("dati_del"),
        "next_update": data.get("prossimo_aggiornamento"),
        "running_block": data.get("blocco_in_corso") if isinstance(data.get("blocco_in_corso"), dict) else None,
        "last_block": data.get("ultimo_blocco") if isinstance(data.get("ultimo_blocco"), dict) else None,
        "discarded": discarded,
        "storia_giri": storia_giri,
        "meta": meta,
    }


# --- Esploratore chat -------------------------------------------------------

def _safe_segment(value: Any, *, suffix: str = "") -> str:
    if not isinstance(value, str) or not value or "/" in value or "\\" in value or "\x00" in value or value in (".", "..") or value.startswith("."):
        raise DocumentNotFound(str(value))
    if suffix and not value.endswith(suffix):
        raise DocumentNotFound(value)
    return value


def chats_index() -> dict:
    """Indice delle chat simulate (`conversazioni-simulate/decisioni/chat-indice.json`)."""
    path = _root() / CHAT_INDEX_FILE
    empty = {"available": False, "chats": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty
    except (OSError, ValueError) as exc:
        logger.warning("Indice chat non leggibile (%s): %s", path, exc)
        return empty
    chats = data.get("chats") if isinstance(data, dict) else None
    if not isinstance(chats, list):
        return empty
    return {
        "available": True,
        "generated": data.get("generated"),
        "chats": [item for item in chats if isinstance(item, dict)],
    }


def _match_log(logs: list[dict], idx: int, step: str | None) -> tuple[dict | None, int]:
    for pos in range(idx, len(logs)):
        phase = logs[pos].get("phase")
        if not step or not phase or phase == step:
            return logs[pos], pos + 1
    return None, idx


def chat_detail(folder: str, file: str) -> dict[str, Any]:
    """Dettaglio completo di una chat simulata con etichette del giudice e log per turno."""
    safe_folder = _safe_folder(_safe_segment(folder))
    if safe_folder is None:
        raise DocumentNotFound(folder)
    safe_file = _safe_segment(file, suffix=".json")
    root = _root()
    raw_path = root / "conversazioni-simulate" / "modelli" / safe_folder / safe_file
    if not _inside(root, raw_path) or not raw_path.resolve().is_file() or raw_path.stat().st_size > DOC_MAX_BYTES:
        raise DocumentNotFound(f"{folder}/{file}")
    conv = json.loads(raw_path.resolve().read_text(encoding="utf-8", errors="replace"))
    dec_path = root / "conversazioni-simulate" / "decisioni" / safe_folder / safe_file
    dec_turns_by_i: dict[int, dict] = {}
    if _inside(root, dec_path) and dec_path.resolve().is_file() and dec_path.stat().st_size <= DOC_MAX_BYTES:
        try:
            dec = json.loads(dec_path.resolve().read_text(encoding="utf-8", errors="replace"))
            for item in dec.get("turns") or []:
                if isinstance(item, dict) and isinstance(item.get("i"), int):
                    dec_turns_by_i[item["i"]] = item
        except (OSError, ValueError):
            pass

    logs = conv.get("logs") or []
    log_idx = 0
    merged = []
    for i, turn in enumerate(conv.get("transcript") or []):
        if not isinstance(turn, dict):
            continue
        dt = dec_turns_by_i.get(i, {})
        entry: dict[str, Any] = {
            "i": i,
            "role": turn.get("role"),
            "step": turn.get("step"),
            "kind": turn.get("kind"),
            "content": turn.get("content") or "",
        }
        if turn.get("role") == "assistant":
            matched_log = None
            if not turn.get("error") and logs:
                matched_log, log_idx = _match_log(logs, log_idx, turn.get("step"))
            entry.update({
                "seconds": turn.get("seconds"),
                "first_token_seconds": turn.get("first_token_seconds"),
                "error": turn.get("error"),
                "signals": turn.get("signals"),
                "step_closed_by_signal": turn.get("step_closed_by_signal"),
                "checks": turn.get("checks"),
                "blockers": dt.get("blockers") or [],
                "worst_severity": dt.get("worst_severity"),
                "grid": dt.get("grid") or {},
                "step_kind": dt.get("step_kind"),
                "v3_code": dt.get("v3_code"),
                "log": {
                    "provider": matched_log.get("provider"),
                    "model": matched_log.get("model"),
                    "cost_usd": matched_log.get("cost_usd"),
                    "attempts": matched_log.get("attempts"),
                    "certified_strategy_ids": matched_log.get("certified_strategy_ids"),
                    "recommended_strategy_ids": matched_log.get("recommended_strategy_ids"),
                } if matched_log else None,
            })
        else:
            entry.update({
                "reading": dt.get("reading"),
                "route": dt.get("route"),
                "clarify": dt.get("clarify"),
            })
        merged.append(entry)

    inst = (conv.get("instrument") or "").upper()
    scores_all = conv.get("scores") if isinstance(conv.get("scores"), dict) else None
    inst_scores = scores_all.get(conv.get("instrument") or "") if scores_all else None
    return {
        "folder": safe_folder,
        "file": safe_file,
        "instrument": conv.get("instrument"),
        "persona": conv.get("persona"),
        "language": conv.get("language"),
        "channel": conv.get("channel"),
        "reasoning": conv.get("reasoning", "on"),
        "profile": conv.get("profile", "default"),
        "scores": inst_scores,
        "inverted_factors": sorted(_INVERTED_FACTORS.get(inst, set())),
        "student_model": conv.get("student_model"),
        "expected": conv.get("expected"),
        "finished": conv.get("finished"),
        "cost_usd": conv.get("cost_usd"),
        "turns": merged,
    }
