#!/usr/bin/env bash
# Lightweight tests for the school-server package (#212). No production stack,
# no privileged ports, no builds: shellcheck (when present) + compose config.
set -euo pipefail
DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if command -v shellcheck >/dev/null 2>&1; then
    shellcheck "$DIR"/*.sh
    echo "shellcheck: OK"
else
    echo "shellcheck non installato: salto (apt install shellcheck)"
fi

python3 -m unittest discover -s "$DIR/tests" -p 'test_*.py' -v
