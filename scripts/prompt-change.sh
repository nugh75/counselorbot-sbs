#!/usr/bin/env bash
# Run scripts/prompt_changes.py inside a running backend container.
# Same command for the test instance and for production: only the name changes
# (counselorbot_test_backend / counselorbot_backend).
#
#   scripts/prompt-change.sh <container> <plan.json>                 # prova a secco
#   scripts/prompt-change.sh <container> <plan.json> --apply         # applica
#   scripts/prompt-change.sh <container> --revert <backup.json>      # prova a secco del ritorno
#   scripts/prompt-change.sh <container> --revert <backup.json> --apply
#
# The image does not contain scripts/: the engine and the input file are copied
# to a temporary folder in the container, run with the container's own database
# settings, and removed. Backups written by --apply come back to
# $PROMPT_CHANGE_BACKUP_DIR (default: prompt-change-backups/ in the repository).
# Procedure: docs/operations/prompt-promotion.md
set -euo pipefail

usage() { sed -n '5,8p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

repo=$(cd "$(dirname "$0")/.." && pwd)
[ $# -ge 2 ] || usage
container=$1; shift

engine_args=()
if [ "$1" = "--revert" ]; then
  [ $# -ge 2 ] || usage
  input=$2; shift 2
  input_flag=(--revert)
else
  input=$1; shift
  input_flag=()
fi
for arg in "$@"; do
  case $arg in
    --apply) engine_args+=(--apply) ;;
    *) usage ;;
  esac
done
[ -f "$input" ] || { echo "File non trovato: $input" >&2; exit 2; }

backup_dir=${PROMPT_CHANGE_BACKUP_DIR:-$repo/prompt-change-backups}
remote=/tmp/prompt-change-$$-$RANDOM
docker exec "$container" mkdir -p "$remote/backups"
trap 'docker exec "$container" rm -rf "$remote" >/dev/null 2>&1 || true' EXIT

docker cp -q "$repo/scripts/prompt_changes.py" "$container:$remote/prompt_changes.py"
docker cp -q "$input" "$container:$remote/input.json"

status=0
docker exec -w /app "$container" python "$remote/prompt_changes.py" \
  "${input_flag[@]}" "$remote/input.json" "${engine_args[@]}" --backup-dir "$remote/backups" || status=$?

# Bring back any backup the run wrote, then print the host-side revert command.
local_tmp=$(mktemp -d)
docker cp -q "$container:$remote/backups/." "$local_tmp/"
shopt -s nullglob
for file in "$local_tmp"/*.json; do
  mkdir -p "$backup_dir"
  mv -n "$file" "$backup_dir/"
  saved="$backup_dir/$(basename "$file")"
  echo
  echo "Copia di ritorno salvata sull'host: $saved"
  echo "Per tornare indietro (prova a secco, poi con --apply):"
  echo "  scripts/prompt-change.sh $container --revert $saved"
done
rm -rf "$local_tmp"
exit "$status"
