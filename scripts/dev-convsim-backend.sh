#!/usr/bin/env bash
# Backend dev for the conversation simulator (scripts/simulate_conversations.py).
#
# - Dedicated database counselorbot_convsim_test on the dev Postgres (:5435).
#   On first run it copies ONLY configuration tables from production
#   (prompts, guided steps, counselors, presets, skills, catalogues): no users,
#   no results, no logs, no notebooks. Personal counselors are dropped.
# - Local models only: no API keys and no OmniRoute are passed, so a fallback to an
#   API provider fails and shows up in the transcript instead of hiding a local failure.
# - Runs this checkout's backend (mounted into the backend image, Python 3.12), or the one of
#   CONVSIM_BACKEND_SRC (another worktree, e.g. for the "lettura" variant), with uvicorn --reload,
#   published on 127.0.0.1:8002 only,
#   trusted forward-auth secret "dev-local-only" (identity injected by the
#   simulator through Remote-* headers).
# Stop: docker stop counselorbot-convsim-backend. Drop the DB:
#   docker exec counselorbot_postgres dropdb -U "$POSTGRES_USER" counselorbot_convsim_test
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT/.env}"
SRC="${CONVSIM_BACKEND_SRC:-$ROOT}"  # backend code; data dirs stay in this checkout's .convsim/
# shellcheck disable=SC1090
set -a; source "$ENV_FILE"; set +a

DB=counselorbot_convsim_test
PG=counselorbot_postgres
PORT=8002
if ss -ltn | grep -q "127.0.0.1:$PORT "; then echo "Port $PORT busy" >&2; exit 1; fi

psql_q() { docker exec -i "$PG" psql -U "$POSTGRES_USER" -v ON_ERROR_STOP=0 -qAt "$@"; }
if [ -z "$(psql_q -d postgres -c "select 1 from pg_database where datname='$DB'")" ]; then
  echo "Creating $DB with production configuration tables only"
  docker exec "$PG" createdb -U "$POSTGRES_USER" "$DB"
  TABLES="configs model_presets counselors guided_steps guided_step_questions guided_step_skills skills instruments factors certified_strategies certified_readings questionnaire_items"
  ARGS=(); for t in $TABLES; do ARGS+=(-t "public.$t"); done
  docker exec "$PG" pg_dump -U "$POSTGRES_USER" -d counselorbot --no-owner "${ARGS[@]}" | psql_q -d "$DB" >/dev/null 2>&1 || true
  psql_q -d "$DB" <<SQL
DELETE FROM counselors WHERE owner_username IS NOT NULL;
SQL
fi

mkdir -p "$ROOT/.convsim/session_memory" "$ROOT/.convsim/rag_index"
# ponytail: the backend image already has Python 3.12 and every dependency;
# this checkout is mounted over /app, so production containers stay untouched.
exec docker run --rm --name counselorbot-convsim-backend -p "127.0.0.1:$PORT:$PORT" \
  -v "$SRC:/app" -v "$ROOT/.convsim:/app/.convsim" -w /app \
  -e DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@host.docker.internal:5435/$DB" \
  -e OLLAMA_BASE_URL -e LLAMACPP_BASE_URL -e PRIVACY_LOCAL_HOSTS -e OPENROUTER_API_KEY \
  -e AI4AUTH_VERIFY_URL="" -e TELEGRAM_BOT_ENABLED=false \
  -e FORWARD_AUTH_SHARED_SECRET="dev-local-only" \
  -e OLLAMA_NUM_CTX -e OLLAMA_KEEP_ALIVE -e POSTGRES_USER -e POSTGRES_PASSWORD \
  -e SESSION_MEMORY_DIR=/app/.convsim/session_memory -e RAG_INDEX_DIR=/app/.convsim/rag_index \
  -e RAG_DOCS_DIR=/app/docs -e COUNSELORBOT_DOCS_DIR=/app/docs-counselorbot \
  "${IMAGE:-counselorbot-10-step-backend}" \
  uvicorn backend.main:app --reload --reload-dir backend --host 0.0.0.0 --port "$PORT"
