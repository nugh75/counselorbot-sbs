"""Esporta in forma anonima le risposte di una prova di valutazione (#1140).

    EVALUATION_EXPORT_SALT=... python scripts/export_evaluations.py <task> <out.json>

Ogni valutatore diventa un identificativo HMAC dello username con il sale di
`EVALUATION_EXPORT_SALT`: stabile fra esportazioni con lo stesso sale, mai
nomi o email. Conservare il sale fuori dal repository.
"""
import argparse
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv()

if not os.getenv("DATABASE_URL"):
    user = os.getenv("POSTGRES_USER", "counselorbot_user")
    pwd = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_HOST_PORT", "5435")
    db = os.getenv("POSTGRES_DB", "counselorbot")
    os.environ["DATABASE_URL"] = f"postgresql://{user}:{pwd}@{host}:{port}/{db}"

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal  # noqa: E402
from backend.research_evaluations import export_answers  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", help="id della prova (campo id di valutazione.json)")
    parser.add_argument("out", help="file JSON da scrivere")
    args = parser.parse_args()

    salt = os.getenv("EVALUATION_EXPORT_SALT", "")
    if not salt:
        print("EVALUATION_EXPORT_SALT non impostato: serve per anonimizzare i valutatori.", file=sys.stderr)
        return 2
    db = SessionLocal()
    try:
        data = export_answers(db, args.task, salt)
    finally:
        db.close()
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"{len(data['answers'])} risposte di {data['evaluators']} valutatori -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
