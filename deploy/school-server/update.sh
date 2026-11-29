#!/usr/bin/env bash
# Update the school server (#212): backup first, fast-forward the checkout,
# rebuild and restart, then wait for the health check. Migrations run at backend
# startup (backend/main.py). No sudo: no privileged step here.
# SKIP_GIT_PULL=1 skips git (offline test / packaged copy).
set -euo pipefail
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_env_file

echo "Backup prima dell'aggiornamento..."
"$SCRIPT_DIR/backup.sh"

if [ "${SKIP_GIT_PULL:-0}" = "1" ]; then
    echo "SKIP_GIT_PULL=1: salto git pull."
else
    git -C "$REPO_ROOT" pull --ff-only
fi

compose up -d --build --wait --wait-timeout 600
wait_for_health 300
echo "Aggiornamento completato."
