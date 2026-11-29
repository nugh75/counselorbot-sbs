#!/usr/bin/env bash
# Restore a school-server backup (#212). The backend is stopped so no one holds
# the tables while pg_restore --clean replaces them. Requires an explicit
# confirmation (or --yes for automation/tests).
#   ./restore.sh                  # newest backup in ./backups, ask for RESTORE
#   ./restore.sh FILE --yes
set -euo pipefail
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_env_file

ASSUME_YES=0
FILE=""
for arg in "$@"; do
    case "$arg" in
        --yes) ASSUME_YES=1 ;;
        *) FILE="$arg" ;;
    esac
done

BACKUP_DIR=${BACKUP_DIR:-$(env_get BACKUP_DIR)}
BACKUP_DIR=${BACKUP_DIR:-$SCRIPT_DIR/backups}
if [ -z "$FILE" ]; then
    FILE=$(find "$BACKUP_DIR" -maxdepth 1 -name 'school-*.dump' -type f -printf '%T@ %p\n' \
        | sort -rn | awk 'NR==1 {sub(/^[^ ]+ /, ""); print}')
fi
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
    echo "Backup non trovato: ${FILE:-nessuno in $BACKUP_DIR}" >&2
    exit 1
fi

if [ "$ASSUME_YES" -ne 1 ]; then
    echo "Questo SOSTITUISCE i dati del server di scuola con $FILE."
    printf 'Scrivi RESTORE per continuare: '
    read -r answer
    [ "$answer" = "RESTORE" ] || { echo "Annullato."; exit 1; }
fi

POSTGRES_USER=$(env_get POSTGRES_USER)
POSTGRES_DB=$(env_get POSTGRES_DB)

compose stop backend
trap 'compose start backend >/dev/null 2>&1 || true' EXIT

compose exec -T postgres pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
    --clean --if-exists --no-owner --no-acl < "$FILE"

compose start backend
trap - EXIT
wait_for_health 300
echo "Ripristino completato da $FILE"
