#!/usr/bin/env python3
"""Apply a versioned prompt-change plan to the stored prompts, and undo it.

A plan is a JSON file in scripts/prompt_changes/: for each prompt (scope + key)
the approved old sentence(s) and the new one. Default is a dry run that prints,
for each key, whether it is already new, needs changing or is MANCANTE
(neither the old nor the new sentence is there). With --apply the whole plan is
written in one transaction; a single MANCANTE aborts before writing. Before
writing, the full previous texts are saved to a dated backup JSON, and
--revert <backup> puts them back (again dry run first, --apply to write).

Run it through scripts/prompt-change.sh, which copies this file and the plan
into the backend container and the backup back to the host:

    scripts/prompt-change.sh <container> scripts/prompt_changes/<plan>.json
    scripts/prompt-change.sh <container> scripts/prompt_changes/<plan>.json --apply
    scripts/prompt-change.sh <container> --revert prompt-change-backups/<backup>.json

Procedure (test first, production only after the user's written ok):
docs/operations/prompt-promotion.md.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
# From the repository `backend` sits next to scripts/; inside the container the
# engine is copied to /tmp and `backend` is in the working directory (/app).
for candidate in (ROOT, Path.cwd()):
    if (candidate / "backend").is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from backend import prompt_revisions  # noqa: E402

AUTHOR = "prompt_changes"
BACKUP_KIND = "prompt-change-backup"

ALREADY_NEW = "già nuovo"
TO_CHANGE = "da cambiare"
MISSING = "MANCANTE"
ALREADY_REVERTED = "già ripristinato"
TO_REVERT = "da ripristinare"
CHANGED_SINCE = "CAMBIATO DOPO"
BLOCKING = (MISSING, CHANGED_SINCE)


@dataclasses.dataclass(frozen=True)
class Change:
    """One approved substitution. `befores` covers variants of the same phrase."""

    scope: str
    key: str
    befores: tuple[str, ...]
    after: str
    label: str = ""


@dataclasses.dataclass(frozen=True)
class Plan:
    id: str
    note: str
    changes: tuple[Change, ...]
    sha256: str


@dataclasses.dataclass
class KeyResult:
    scope: str
    key: str
    status: str
    missing: list[str] = dataclasses.field(default_factory=list)
    changes: int = 0


def load_plan(path: str | Path) -> Plan:
    raw = Path(path).read_bytes()
    data = json.loads(raw)
    plan_id = data.get("id")
    if not isinstance(plan_id, str) or not plan_id.strip():
        raise ValueError("piano senza 'id'")
    items = data.get("changes")
    if not isinstance(items, list) or not items:
        raise ValueError("piano senza 'changes'")
    changes = []
    for index, item in enumerate(items):
        scope, key = item.get("scope"), item.get("key")
        befores, after = item.get("before"), item.get("after")
        if scope not in prompt_revisions.SCOPES:
            raise ValueError(f"changes[{index}]: scope sconosciuto {scope!r}")
        if not isinstance(key, str) or not key:
            raise ValueError(f"changes[{index}]: 'key' mancante")
        if isinstance(befores, str):
            befores = [befores]
        if not isinstance(befores, list) or not befores or not all(isinstance(b, str) and b for b in befores):
            raise ValueError(f"changes[{index}]: 'before' deve essere una frase o un elenco di frasi non vuote")
        if not isinstance(after, str):
            raise ValueError(f"changes[{index}]: 'after' deve essere una stringa")
        changes.append(Change(scope, key, tuple(befores), after, item.get("label", "")))
    note = data.get("note") or plan_id
    return Plan(plan_id, note, tuple(changes), hashlib.sha256(raw).hexdigest())


def _status(change: Change, value: str | None) -> tuple[str, str | None]:
    if value is None:
        return MISSING, change.befores[0]
    for before in change.befores:
        if before in value:
            return TO_CHANGE, before
    if change.after and change.after in value:
        return ALREADY_NEW, None
    return MISSING, change.befores[0]


def _replace(change: Change, value: str) -> str:
    for before in change.befores:
        if before in value:
            return value.replace(before, change.after)
    return value


def check(db, plan: Plan) -> list[KeyResult]:
    """Dry-run status for every key, in plan order."""
    grouped: dict[tuple[str, str], KeyResult] = {}
    for change in plan.changes:
        # Every phrase of a key is checked against the live text, not a working copy.
        value = prompt_revisions.live_value(db, change.scope, change.key)
        status, missing = _status(change, value)
        result = grouped.setdefault((change.scope, change.key), KeyResult(change.scope, change.key, ALREADY_NEW))
        if status == MISSING:
            result.status = MISSING
            if missing:
                result.missing.append(f"{change.label}: {missing}" if change.label else missing)
        elif status == TO_CHANGE and result.status != MISSING:
            result.status = TO_CHANGE
            result.changes += 1
    return list(grouped.values())


def _database_name(db) -> str:
    try:
        bind = db.get_bind()
        return getattr(getattr(bind, "engine", bind).url, "database", "") or ""
    except Exception:
        return ""


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _write_backup(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()


def apply(db, plan: Plan, backup_dir: str | Path, *, now: dt.datetime | None = None):
    """Validate the whole plan, save the previous texts, then write in one transaction.

    Returns (results, phrases_replaced, backup_path or None when nothing changes).
    Raises RuntimeError without writing when any phrase is MANCANTE. Does not commit.
    """
    results = check(db, plan)
    missing = [result for result in results if result.status == MISSING]
    if missing:
        details = "; ".join(f"{r.scope}:{r.key} -> {', '.join(r.missing)}" for r in missing)
        raise RuntimeError(f"Frasi mancanti, nessuna scrittura: {details}")

    originals: dict[tuple[str, str], str] = {}
    updated: dict[tuple[str, str], str] = {}
    replaced = 0
    for change in plan.changes:
        target = (change.scope, change.key)
        if target not in updated:
            originals[target] = prompt_revisions.live_value(db, change.scope, change.key)
            updated[target] = originals[target]
        new_value = _replace(change, updated[target])
        if new_value != updated[target]:
            updated[target] = new_value
            replaced += 1

    entries = [
        {"scope": scope, "key": key, "before": originals[(scope, key)], "after": value}
        for (scope, key), value in updated.items()
        if value != originals[(scope, key)]
    ]
    if not entries:
        return results, 0, None

    stamp = now or _now()
    backup_path = Path(backup_dir) / f"{plan.id}-{stamp.strftime('%Y%m%dT%H%M%SZ')}.json"
    _write_backup(backup_path, {
        "kind": BACKUP_KIND,
        "plan": plan.id,
        "plan_sha256": plan.sha256,
        "note": plan.note,
        "database": _database_name(db),
        "created_at": stamp.isoformat(),
        "entries": entries,
    })

    for entry in entries:
        scope, key = entry["scope"], entry["key"]
        prompt_revisions.ensure_baseline(db, scope, key, entry["before"])
        if not prompt_revisions.write_live(db, scope, key, entry["after"]):
            raise RuntimeError(f"Riga sparita durante l'applicazione: {scope}:{key}")
        prompt_revisions.record(
            db, scope, key, entry["after"], prompt_revisions.ORIGIN_ADMIN, author=AUTHOR, note=plan.note,
        )
    db.flush()
    return results, replaced, backup_path


def load_backup(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("kind") != BACKUP_KIND or not isinstance(data.get("entries"), list):
        raise ValueError(f"{path}: non è una copia di ritorno di prompt_changes")
    return data


def check_revert(db, backup: dict) -> list[KeyResult]:
    """For every saved key: already back, to revert, or changed since (blocks)."""
    results = []
    for entry in backup["entries"]:
        live = prompt_revisions.live_value(db, entry["scope"], entry["key"])
        if live is None:
            result = KeyResult(entry["scope"], entry["key"], MISSING, ["riga assente"])
        elif live == entry["before"]:
            result = KeyResult(entry["scope"], entry["key"], ALREADY_REVERTED)
        elif live == entry["after"]:
            result = KeyResult(entry["scope"], entry["key"], TO_REVERT)
        else:
            result = KeyResult(entry["scope"], entry["key"], CHANGED_SINCE,
                               ["il testo vivo non è quello scritto dal piano: modificato dopo"])
        results.append(result)
    return results


def revert(db, backup: dict) -> tuple[list[KeyResult], int]:
    """Put the saved texts back. Raises RuntimeError without writing on any block. Does not commit."""
    results = check_revert(db, backup)
    blocked = [result for result in results if result.status in BLOCKING]
    if blocked:
        details = "; ".join(f"{r.scope}:{r.key} -> {r.status}" for r in blocked)
        raise RuntimeError(f"Ritorno bloccato, nessuna scrittura: {details}")
    note = f"ritorno indietro: {backup.get('plan', '?')} del {backup.get('created_at', '?')}"
    written = 0
    for entry, result in zip(backup["entries"], results):
        if result.status != TO_REVERT:
            continue
        scope, key = entry["scope"], entry["key"]
        prompt_revisions.ensure_baseline(db, scope, key, entry["after"])
        if not prompt_revisions.write_live(db, scope, key, entry["before"]):
            raise RuntimeError(f"Riga sparita durante il ritorno: {scope}:{key}")
        prompt_revisions.record(
            db, scope, key, entry["before"], prompt_revisions.ORIGIN_ADMIN, author=AUTHOR, note=note,
        )
        written += 1
    db.flush()
    return results, written


def _print(results: Iterable[KeyResult]) -> None:
    for result in results:
        extra = ""
        if result.status == TO_CHANGE:
            extra = f" ({result.changes} frasi)"
        elif result.missing:
            extra = " - " + "; ".join(result.missing)
        print(f"{result.scope}:{result.key:<32} {result.status}{extra}")


def main(argv: list[str] | None = None, session_factory=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("plan", nargs="?", help="file JSON del piano (scripts/prompt_changes/...)")
    target.add_argument("--revert", metavar="BACKUP", help="copia di ritorno da rimettere")
    parser.add_argument("--apply", action="store_true", help="scrivi davvero, in una transazione")
    parser.add_argument("--backup-dir", default="prompt-change-backups", help="dove salvare la copia di ritorno")
    args = parser.parse_args(argv)

    if session_factory is None:
        from backend.database import SessionLocal as session_factory

    db = session_factory()
    try:
        print(f"Database: {_database_name(db) or '?'}")
        if args.revert:
            backup = load_backup(args.revert)
            print(f"Ritorno indietro: piano {backup.get('plan')} applicato il {backup.get('created_at')}\n")
            if not args.apply:
                results = check_revert(db, backup)
                _print(results)
                print("\nProva a secco: nessuna scrittura. Aggiungi --apply per tornare indietro.")
                return 1 if any(r.status in BLOCKING for r in results) else 0
            results, written = revert(db, backup)
            db.commit()
            _print(results)
            print(f"\nRipristinati {written} prompt in una transazione.")
            return 0

        plan = load_plan(args.plan)
        print(f"Piano: {plan.id} (sha256 {plan.sha256[:12]})\n")
        if not args.apply:
            results = check(db, plan)
            _print(results)
            print("\nProva a secco: nessuna scrittura. Aggiungi --apply per applicare.")
            return 1 if any(r.status == MISSING for r in results) else 0
        results, replaced, backup_path = apply(db, plan, args.backup_dir)
        db.commit()
        _print(results)
        if backup_path is None:
            print("\nNiente da cambiare: nessuna scrittura, nessuna copia di ritorno.")
        else:
            print(f"\nApplicate {replaced} sostituzioni in una transazione.")
            print(f"Copia dei testi precedenti: {backup_path}")
            print(f"Per tornare indietro: --revert {backup_path} (prova a secco, poi --apply)")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
