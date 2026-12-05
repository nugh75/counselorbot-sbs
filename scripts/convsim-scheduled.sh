#!/usr/bin/env bash
# Run ONE pending block of the conversation-simulation queue, then stop.
#
# Meant for cron (see docs/operations/conversation-simulation.md). Each run:
#   1. takes a lock, so two runs never overlap;
#   2. skips if production used Ollama in the last 10 minutes (students first);
#   3. takes the next pending block of docs/audit/conversazioni-simulate/queue.json;
#   4. starts the dev backend if needed (scripts/dev-convsim-backend.sh, test DB only);
#   5. for a model block, swaps the model of Luz's preset (17) in the TEST DB, restored on exit;
#   6. runs the block with a 45-minute timeout (the simulator resumes what is already saved);
#   7. regenerates docs/audit/conversazioni-simulate/summary.md and stops what it started.
# Log: .convsim/scheduled.log. Never touches production data.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AUDIT="$ROOT/docs/audit/conversazioni-simulate"
Q="$AUDIT/queue.json"
mkdir -p "$ROOT/.convsim"
exec >>"$ROOT/.convsim/scheduled.log" 2>&1
log() { echo "$(date -Is) $*"; }

exec 9>"$ROOT/.convsim/scheduled.lock"
flock -n 9 || { log "skip: another run holds the lock"; exit 0; }
export ENV_FILE="${ENV_FILE:-$HOME/counselorbot-sbs/.env}"  # read here and by dev-convsim-backend.sh
set -a; source "$ENV_FILE"; set +a
TESTDB=counselorbot_convsim_test PRESET=17 ORIGINAL_MODEL=qwen4:latest CONTAINER=counselorbot-convsim-backend
psql_q() { docker exec -i counselorbot_postgres psql -U "$POSTGRES_USER" -d "$1" -qAt -c "$2"; }

busy=$(psql_q counselorbot "SELECT count(*) FROM logs WHERE action = 'chat_message' AND provider = 'ollama' AND timestamp > now() - interval '10 minutes'") \
  || { log "skip: cannot read production activity (docker/postgres down?)"; exit 0; }
[ "$busy" = 0 ] || { log "skip: production used Ollama $busy times in the last 10 minutes"; exit 0; }

# The lock is ours, so a block left "running" was cut short (reboot, kill): it is pending again.
id=$(jq -r '[.blocks[] | select((.status == "pending" or .status == "running") and .attempts < 3)][0].id // empty' "$Q")
[ -n "$id" ] || { log "queue empty"; exit 0; }
block=$(jq -c --arg id "$id" '.blocks[] | select(.id == $id)' "$Q")
set_status() {
  local tmp; tmp=$(mktemp)
  jq --arg id "$id" --arg st "$1" --arg note "$2" --arg t "$(date -Is)" \
    '(.blocks[] | select(.id == $id)) |= (.status = $st | .note = $note | .updated = $t | .attempts += (if $st == "running" then 1 else 0 end))' \
    "$Q" >"$tmp" && mv "$tmp" "$Q"
}

started=0 model=$(jq -r '.model // empty' <<<"$block")
cleanup() {
  [ -n "$model" ] && psql_q "$TESTDB" "UPDATE model_presets SET model = '$ORIGINAL_MODEL' WHERE id = $PRESET" >/dev/null
  [ "$started" = 1 ] && docker stop "$CONTAINER" >/dev/null && log "dev backend stopped"
}
trap cleanup EXIT

if ! docker ps --format '{{.Names}}' | grep -qx "$CONTAINER"; then
  if ss -ltn | grep -q ":8002 "; then log "skip: port 8002 is used by another dev environment"; exit 0; fi
  # 9>&-: the backend must not inherit the lock, or it would outlive this run holding it
  setsid nohup bash "$ROOT/scripts/dev-convsim-backend.sh" >"$ROOT/.convsim/backend.log" 2>&1 </dev/null 9>&- &
  started=1
  for _ in $(seq 60); do curl -fs http://127.0.0.1:8002/health >/dev/null && break; sleep 3; done
  curl -fs http://127.0.0.1:8002/health >/dev/null || { log "dev backend did not start, see .convsim/backend.log"; exit 1; }
  log "dev backend started"
fi

if [ -n "$model" ]; then
  psql_q "$TESTDB" "UPDATE model_presets SET model = '$model' WHERE id = $PRESET" >/dev/null
  export CONVSIM_LOCAL_MODEL="$model"
fi
mapfile -t args < <(jq -r '.args[]' <<<"$block")
out="$AUDIT/$(jq -r .out <<<"$block")"
set_status running ""
log "block $id: ${args[*]} -> $out"
timeout 45m python3 -u "$ROOT/scripts/simulate_conversations.py" "${args[@]}" --out "$out" >/dev/null
rc=$?
attempts=$(jq -r --arg id "$id" '.blocks[] | select(.id == $id) | .attempts' "$Q")
case "$rc" in
  0) set_status done "" ;;
  124) set_status "$([ "$attempts" -ge 3 ] && echo failed || echo pending)" "timeout after 45 min (saved conversations are kept)" ;;
  *) set_status "$([ "$attempts" -ge 3 ] && echo failed || echo pending)" "exit $rc, see .convsim/scheduled.log" ;;
esac
log "block $id exit $rc"
python3 "$ROOT/scripts/simulate_conversations.py" --summarize >/dev/null && log "summary.md regenerated"
