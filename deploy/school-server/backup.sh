#!/usr/bin/env bash
# Compressed PostgreSQL backup of the school server (#212), with rotation.
# BACKUP_DIR and BACKUP_KEEP can override .env.school (default: ./backups, 14).
set -euo pipefail
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_env_file

POSTGRES_USER=$(env_get POSTGRES_USER)
POSTGRES_DB=$(env_get POSTGRES_DB)
BACKUP_DIR=${BACKUP_DIR:-$(env_get BACKUP_DIR)}
BACKUP_DIR=${BACKUP_DIR:-$SCRIPT_DIR/backups}
BACKUP_KEEP=${BACKUP_KEEP:-$(env_get BACKUP_KEEP)}
BACKUP_KEEP=${BACKUP_KEEP:-14}

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

stamp=$(date -u +%Y%m%dT%H%M%SZ)
file="$BACKUP_DIR/school-$stamp.dump"
tmp="$file.partial"

# Custom format is already compressed and restorable with pg_restore.
compose exec -T postgres pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
    --format=custom --no-owner --no-acl > "$tmp"

# Publish only a readable archive (truncated backups would be useless).
if ! compose exec -T postgres pg_restore --list < "$tmp" >/dev/null; then
    rm -f "$tmp"
    echo "Backup non valido, archiviato scartato: $tmp" >&2
    exit 1
fi
sync "$tmp" 2>/dev/null || true
mv "$tmp" "$file"

# Keep the newest $BACKUP_KEEP dumps; never touch other files.
if [ "$BACKUP_KEEP" -gt 0 ]; then
    while IFS= read -r old; do
        rm -f -- "$old"
    done < <(find "$BACKUP_DIR" -maxdepth 1 -name 'school-*.dump' -type f -printf '%T@ %p\n' \
        | sort -rn | awk -v keep="$BACKUP_KEEP" 'NR>keep {sub(/^[^ ]+ /, ""); print}')
fi

echo "$file"
