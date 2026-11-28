"""Comandi da terminale per il server di scuola (#209).

    python -m backend.manage create-admin --username dirigente

La password viene chiesta in modo interattivo con ``getpass`` (oppure letta da
stdin quando non c'è un terminale): non è mai un argomento, non finisce nella
cronologia della shell né nei log. Il comando crea solo il primo admin
d'istituto; docenti e studenti li crea poi l'admin dal pannello.
"""
import argparse
import getpass
import re
import sys
from datetime import UTC, datetime

from . import database, install_profile, models

USERNAME = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _read_password() -> str:
    if sys.stdin.isatty():
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Ripeti la password: ")
        if password != confirm:
            raise SystemExit("Le password non coincidono.")
    else:
        password = sys.stdin.readline().rstrip("\n")
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise SystemExit(
            f"La password deve avere tra {MIN_PASSWORD_LENGTH} e {MAX_PASSWORD_LENGTH} caratteri."
        )
    return password


def create_admin(username: str) -> int:
    if not install_profile.school_server():
        raise SystemExit(
            "create-admin richiede COUNSELORBOT_PROFILE=school-server."
        )
    username = username.strip().lower()
    if not USERNAME.fullmatch(username):
        raise SystemExit("Username non valido: usa lettere minuscole, numeri, punto, trattino.")

    models.Base.metadata.create_all(bind=database.engine)
    db = database.SessionLocal()
    try:
        exists = db.query(models.InstituteAccount).filter(
            models.InstituteAccount.username == username
        ).first()
        if exists is not None:
            raise SystemExit(f"L'account {username!r} esiste già.")
        password = _read_password()
        # Import qui: auth valida il fornitore all'import e il comando non deve
        # dipendere da quella scelta per poter mostrare i propri errori.
        from . import auth

        now = datetime.now(UTC)
        db.add(models.InstituteAccount(
            username=username,
            password_hash=auth.get_password_hash(password),
            role="institute_admin",
            display_name=None,
            is_active=True,
            must_change_password=False,
            created_at=now,
            updated_at=now,
        ))
        db.commit()
    finally:
        db.close()
    print(f"Admin d'istituto creato: {username}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m backend.manage")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-admin", help="Crea il primo admin d'istituto")
    create.add_argument("--username", required=True)
    args = parser.parse_args(argv)
    if args.command == "create-admin":
        return create_admin(args.username)
    return 2


if __name__ == "__main__":
    sys.exit(main())
