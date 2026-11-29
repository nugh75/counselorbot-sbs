#!/usr/bin/env bash
# Shared helpers for the school-server scripts (#212). No sudo here: privileged
# steps (ports 80/443) stay with the user.
set -euo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
COMPOSE_FILE="$SCRIPT_DIR/docker-compose.school.yml"
ENV_FILE="$SCRIPT_DIR/.env.school"

# Read one KEY=value from .env.school without executing it (values may contain
# spaces, e.g. the Caddy directive) and without clobbering the current shell.
env_get() {
    [ -f "$ENV_FILE" ] || return 1
    sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1
}

require_env_file() {
    if [ ! -f "$ENV_FILE" ]; then
        echo "Manca $ENV_FILE: esegui prima ./install.sh (o crealo da install.sh)." >&2
        exit 1
    fi
}

compose() {
    docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"
}

public_health_url() {
    local origin
    origin=$(env_get COUNSELORBOT_PUBLIC_ORIGIN)
    printf '%s/api/health' "${origin%/}"
}

wait_for_health() {
    local timeout=${1:-300} url start
    url=$(public_health_url)
    start=$SECONDS
    until curl -fsS "$url" >/dev/null 2>&1; do
        if (( SECONDS - start >= timeout )); then
            echo "Health check fallito su $url" >&2
            compose ps >&2 || true
            return 1
        fi
        sleep 3
    done
    echo "Health OK: $url"
}
