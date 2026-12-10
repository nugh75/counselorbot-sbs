#!/usr/bin/env bash
# Run ONE pending block of the conversation-simulation queue, then stop.
#
# Meant for cron (see docs/operations/conversation-simulation.md). Each run:
#   1. takes a lock, so two runs never overlap;
#   2. skips if graphify-cron is running, if production used Ollama in the last 10 minutes
#      (students first) or if Ollama has a model loaded that is not ours;
#   3. takes the next pending block of docs/audit/conversazioni-simulate/queue.json;
#   4. checks the always-on test instance (counselorbot-test, #1139; test DB only) answers;
#   5. for a model block, swaps the model of Luz's preset (17) in the TEST DB and, for a block with
#      "reasoning": "off", turns its disable_thinking on; both restored on exit;
#      a block with "variant": "lettura" turns on, in the TEST DB only, the decision model IN GENERATION (message reading + strategy ranking,
#      $DM_MODEL); restored on exit;
#      a block with "directive": "<key>" switches on that experimental prompt directive (backend
#      experimental_directives.py, config experimental_directives) in the TEST DB only, for the «after» twin;
#      stage_choice also turns on its UI flag stage_choice_ui; switched off on exit;
#      a block with "provider" (e.g. openrouter) sets the preset's provider too: an API model, big channel;
#      API blocks stop being picked once the test DB's API spend reaches $CONVSIM_API_BUDGET (default 10 USD);
#   6. runs the block with a 45-minute timeout (the simulator resumes what is already saved);
#   7. early discard, per model + reasoning variant: from its GATE_MIN_BLOCKS-th finished block on,
#      if its aggregated checks break a threshold below, its remaining blocks become "skipped";
#   8. regenerates docs/audit/conversazioni-simulate.md, the labels (label_decisions.py), the leaderboard rows and the chat
#      reader (render_conversations.py), commits the new files of
#      docs/audit/conversazioni-simulate/ (explicit path, no push).
# Log: .convsim/scheduled.log. Never touches production data.
set -uo pipefail

# --- early discard thresholds (per model) -------------------------------------
GATE_MIN_BLOCKS=4      # finished blocks of a model before it is judged
MAX_BAD_TURNS=0.20     # share of turns with no visible text, the backend canned fallback or an error
MAX_FALLBACK=0.30      # share of calls served by another model
MAX_GARBLED=0.05       # share of turns with corrupted text or other alphabets
MAX_AVG_CHARS=1400     # average visible characters per turn
MAX_AVG_SECONDS=90     # average seconds per turn
# --- other heavy work that must not overlap -----------------------------------
GRAPHIFY_DIR=/home/nugh75/graphify-cron
OLLAMA_URL="${CONVSIM_OLLAMA:-http://host.docker.internal:11434}"
STUDENT_MODEL="${CONVSIM_STUDENT_MODEL:-qwen3.5:9b}"
BRANCH=chore/conversation-simulation
TEST_BASE="${CONVSIM_TEST_BASE:-http://127.0.0.1:8098}" TEST_ENV_FILE="${CONVSIM_TEST_ENV:-$HOME/counselorbot-sbs/.env.test-instance}"
DM_MODEL=tev1:4b-q4_K_M  # decision model in generation for the "lettura" variant (reading and strategies)
# ponytail: student, counselor and DM_MODEL swap on the GPU every turn, so the DM reloads cold (~10 s) and the
# production timeout (2 s) would drop every reading; latency is still logged per turn (latency_ms).
DM_TIMEOUT=20
# API blocks ("provider" other than ollama): spend cap in USD over all API calls of the test DB since the start date
API_BUDGET="${CONVSIM_API_BUDGET:-10}" API_SINCE=2026-12-06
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
TESTDB=counselorbot_convsim_test PRESET=17 ORIGINAL_MODEL=qwen4:latest  # preset 17: disable_thinking false
psql_q() { docker exec -i counselorbot_postgres psql -U "$POSTGRES_USER" -d "$1" -qAt -c "$2"; }

pgrep -f "$GRAPHIFY_DIR/[^ ]*\.(sh|py)" >/dev/null && { log "skip: graphify-cron is running"; exit 0; }
loaded=$(curl -fs -m 10 "$OLLAMA_URL/api/ps" | jq -r '.models[].name') || { log "skip: Ollama unreachable"; exit 0; }
# ponytail: "ours" = a model of the queue, the student, an embedding model or the privacy model
# (qwen3:0.6b, production chats are covered by the logs check); a model loaded by someone else
# lingers for its keep_alive, so this skips a little longer than the other use lasts.
ours=$( { jq -r '.blocks[].model // empty' "$Q"; echo "$STUDENT_MODEL"; echo qwen3:0.6b; echo "$DM_MODEL"; echo d1; } | sort -u)
others=$(grep -v -i embed <<<"$loaded" | grep -v -x -F -f <(echo "$ours") | tr '\n' ' ')
[ -z "${others// }" ] || { log "skip: Ollama is serving other work ($others)"; exit 0; }

busy=$(psql_q counselorbot "SELECT count(*) FROM logs WHERE action = 'chat_message' AND provider = 'ollama' AND timestamp > now() - interval '10 minutes'") \
  || { log "skip: cannot read production activity (docker/postgres down?)"; exit 0; }
[ "$busy" = 0 ] || { log "skip: production used Ollama $busy times in the last 10 minutes"; exit 0; }

spent=$(psql_q counselorbot_convsim_test "SELECT coalesce(sum(cost_usd), 0) FROM logs WHERE provider NOT IN ('ollama', 'llamacpp') AND timestamp >= '$API_SINCE'") || spent=999
api_ok=$(awk -v s="$spent" -v b="$API_BUDGET" 'BEGIN { print (s < b) ? "true" : "false" }')
[ "$api_ok" = true ] || log "API budget reached (spent $spent USD of $API_BUDGET): API blocks are left pending"
# The lock is ours, so a block left "running" was cut short (reboot, kill): it is pending again.
id=${CONVSIM_BLOCK:-$(jq -r --argjson api "$api_ok" '[.blocks[] | select((.status == "pending" or .status == "running") and .attempts < 3)
  | select($api or ((.provider // "ollama") == "ollama"))][0].id // empty' "$Q")}  # CONVSIM_BLOCK: run that one
[ -n "$id" ] || { log "queue empty"; exit 0; }
block=$(jq -c --arg id "$id" '.blocks[] | select(.id == $id)' "$Q")
set_status() {
  local tmp; tmp=$(mktemp)
  jq --arg id "$id" --arg st "$1" --arg note "$2" --arg t "$(date -Is)" \
    '(.blocks[] | select(.id == $id)) |= (.status = $st | .note = $note | .updated = $t | .attempts += (if $st == "running" then 1 else 0 end))' \
    "$Q" >"$tmp" && mv "$tmp" "$Q"
}

provider=$(jq -r '.provider // "ollama"' <<<"$block") model=$(jq -r '.model // empty' <<<"$block") reasoning=$(jq -r '.reasoning // "on"' <<<"$block") variant=$(jq -r '.variant // ""' <<<"$block")
# "directive": key of backend/experimental_directives.py switched on for this block only (the «after» twin).
directive=$(jq -r '.directive // ""' <<<"$block")
[ -n "$block" ] || { log "block $id not in the queue"; exit 1; }
dm_set() {  # decision model in generation, test DB only (rows seeded by the lettura backend at startup)
  psql_q "$TESTDB" "INSERT INTO configs (key, value) VALUES ('decision_message_reading', '$1'), ('decision_strategy_ranking', '$1'),
    ('decision_reading_model', '$DM_MODEL'), ('decision_model', '$2'), ('decision_timeout_seconds', '$3')
    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value" >/dev/null
}
directive_set() {  # experimental prompt directives, test DB only; empty = none
  # stage_choice goes with its UI flag stage_choice_ui (#1162), like in the app (#1167).
  local ui=false; [[ ",$1," == *,stage_choice,* ]] && ui=true
  psql_q "$TESTDB" "INSERT INTO configs (key, value) VALUES ('experimental_directives', '$1'), ('stage_choice_ui', '$ui')
    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value" >/dev/null
}
cleanup() {
  [ -n "$model" ] && psql_q "$TESTDB" "UPDATE model_presets SET provider = 'ollama', model = '$ORIGINAL_MODEL', disable_thinking = false WHERE id = $PRESET" >/dev/null
  [ "$variant" = lettura ] && dm_set false d1 2
  [ -n "$directive" ] && directive_set ""
  return 0
}
trap cleanup EXIT

# Test instance counselorbot-test (#1139): always on, code of the test-env branch (main + the PRs on trial,
# the decision model in generation included), DB counselorbot_convsim_test. Nothing to start or stop here.
curl -fs -m 10 "$TEST_BASE/health" >/dev/null || { log "skip: test instance not answering at $TEST_BASE (scripts/test-instance.sh status)"; exit 0; }
export CONVSIM_BASE="$TEST_BASE" CONVSIM_SECRET="$(sed -n 's/^FORWARD_AUTH_SHARED_SECRET=//p' "$TEST_ENV_FILE" | tail -n 1)"

if [ -n "$model" ]; then
  psql_q "$TESTDB" "UPDATE model_presets SET provider = '$provider', model = '$model', disable_thinking = $([ "$reasoning" = off ] && echo true || echo false) WHERE id = $PRESET" >/dev/null
  export CONVSIM_LOCAL_MODEL="$model" CONVSIM_REASONING="$reasoning" CONVSIM_PROVIDER="$provider"
fi
if [ "$variant" = lettura ]; then
  dm_set true "$DM_MODEL" "$DM_TIMEOUT"
  export CONVSIM_VARIANT=lettura CONVSIM_DM_READING="$DM_MODEL" CONVSIM_DM_STRATEGY="$DM_MODEL"
fi
if [ -n "$directive" ]; then
  [[ "$directive" =~ ^[a-z_,]+$ ]] || { log "block $id: invalid directive '$directive'"; exit 1; }
  directive_set "$directive"
  export CONVSIM_DIRECTIVE="$directive"
fi
mapfile -t args < <(jq -r '.args[]' <<<"$block")
out_rel=$(jq -r .out <<<"$block")
out="$AUDIT/$out_rel"
set_status running ""
# Show the running block on the Modifiche page now, not only when it ends (#1195).
python3 "$ROOT/scripts/experiment_rows.py" >/dev/null || log "experiment rows not regenerated"
log "block $id ($provider, reasoning $reasoning${variant:+, variant $variant}${directive:+, directive $directive}): ${args[*]} -> $out"
timeout 45m python3 -u "$ROOT/scripts/simulate_conversations.py" "${args[@]}" --out "$out" >/dev/null
rc=$?
attempts=$(jq -r --arg id "$id" '.blocks[] | select(.id == $id) | .attempts' "$Q")
case "$rc" in
  0) set_status done "" ;;
  124) set_status "$([ "$attempts" -ge 3 ] && echo failed || echo pending)" "timeout after 45 min (saved conversations are kept)" ;;
  *) set_status "$([ "$attempts" -ge 3 ] && echo failed || echo pending)" "exit $rc, see .convsim/scheduled.log" ;;
esac
log "block $id exit $rc"

if [ -n "$model" ]; then
  same='select(.out == $o)'  # scope early discard strictly to the current round/variant output folder
  finished=$(jq --arg o "$out_rel" "[.blocks[] | $same | select(.status == \"done\")] | length" "$Q")
  if [ "$finished" -ge "$GATE_MIN_BLOCKS" ]; then
    why=$(python3 "$ROOT/scripts/simulate_conversations.py" --gate "$out" \
      --thresholds "$MAX_BAD_TURNS" "$MAX_FALLBACK" "$MAX_GARBLED" "$MAX_AVG_CHARS" "$MAX_AVG_SECONDS")
    if [ -n "$why" ]; then
      tmp=$(mktemp)
      jq --arg o "$out_rel" --arg note "scarto precoce dopo $finished blocchi: $why" --arg t "$(date -Is)" \
        "(.blocks[] | $same | select(.status == \"pending\")) |= (.status = \"skipped\" | .note = \$note | .updated = \$t)" \
        "$Q" >"$tmp" && mv "$tmp" "$Q"
      log "model $model reasoning $reasoning${variant:+ variant $variant} ($out_rel) discarded: $why"
    fi
  fi
fi

python3 "$ROOT/scripts/simulate_conversations.py" --summarize >/dev/null && log "report regenerated"
# Labels (cached: only the new turns go to the decision models) and chat reader, still under our lock.
CONVSIM_LOCK_HELD=1 timeout 30m python3 "$ROOT/scripts/label_decisions.py" --ollama "$OLLAMA_URL" >/dev/null && log "labels regenerated"
python3 "$ROOT/scripts/leaderboard_rows.py" >/dev/null && log "leaderboard rows regenerated"
python3 "$ROOT/scripts/experiment_rows.py" >/dev/null && log "experiment rows regenerated"
python3 "$ROOT/scripts/chat_index.py" >/dev/null && log "chat index regenerated"
python3 "$ROOT/scripts/render_conversations.py" >/dev/null && log "chat reader regenerated"
# Commit only the audit folder (explicit path: other work in this tree stays out), never push.
if [ "$(git -C "$ROOT" branch --show-current)" = "$BRANCH" ]; then
  git -C "$ROOT" add -- "$AUDIT"
  git -C "$ROOT" diff --cached --quiet -- "$AUDIT" \
    || { git -C "$ROOT" commit -q -m "docs: add simulated conversation $id" -- "$AUDIT" && log "committed $id"; }
else
  log "not on $BRANCH: transcripts left uncommitted"
fi

# Chain the next block now instead of idling until the next cron tick (~5 min lost per block, #1191).
# The new run re-checks everything (production load, graphify, queue); capped so cron takes over regularly.
chain=${CONVSIM_CHAIN:-0}
if [ -z "${CONVSIM_BLOCK:-}" ] && [ "$chain" -lt 11 ]; then
  flock -u 9
  CONVSIM_CHAIN=$((chain + 1)) exec "$0"
fi
