#!/usr/bin/env bash
# =====================================================================
# Istanza di test counselorbot-test (#1139), separata dalla produzione.
#
#   scripts/test-instance.sh sync     # ricrea test-env = main + rami in deploy/test-env-branches.txt
#   scripts/test-instance.sh up       # avvia (build se manca l'immagine) il progetto counselorbot-test
#   scripts/test-instance.sh rebuild  # ricostruisce e ricrea i container del test
#   scripts/test-instance.sh down     # ferma e rimuove i container del test (volumi conservati)
#   scripts/test-instance.sh status   # container, commit di test-env, rami fusi
#
# Ogni comando Compose usa `-p counselorbot-test`: la produzione
# (`counselorbot-10-step`) non viene mai toccata. Il codice viene dal worktree
# del ramo `test-env`; configurazione e `.env.test-instance` dalla checkout
# principale. Guida: docs/operations/test-instance.md.
#
# Variabili facoltative:
#   TEST_ENV_WORKTREE    worktree di test-env (default: <checkout principale>-test-env)
#   TEST_INSTANCE_ENV    file env del test (default: <checkout principale>/.env.test-instance)
# =====================================================================
set -euo pipefail

SCRIPT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Prima voce di `git worktree list` = checkout principale (dove vivono .env).
MAIN_DIR="$(git -C "$SCRIPT_ROOT" worktree list --porcelain | awk 'NR==1 {print $2}')"
WORKTREE="${TEST_ENV_WORKTREE:-${MAIN_DIR}-test-env}"
ENV_FILE="${TEST_INSTANCE_ENV:-$MAIN_DIR/.env.test-instance}"
BRANCHES_FILE="$SCRIPT_ROOT/deploy/test-env-branches.txt"
COMPOSE_FILE="$SCRIPT_ROOT/docker-compose.test.yml"
PROJECT="counselorbot-test"
BRANCH="test-env"

die() { echo "Errore: $*" >&2; exit 1; }

compose() {
  # Percorsi assoluti per gli env_file del container (vedi docker-compose.test.yml).
  COUNSELORBOT_BASE_ENV_FILE="$MAIN_DIR/.env" \
  TEST_INSTANCE_ENV_FILE="$ENV_FILE" \
    docker compose -p "$PROJECT" -f "$COMPOSE_FILE" \
      --project-directory "$WORKTREE" --env-file "$ENV_FILE" "$@"
}

env_value() {
  sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1
}

check_env() {
  [[ -f "$ENV_FILE" ]] || die "manca $ENV_FILE (copiare .env.test-instance.example)"
  [[ -d "$WORKTREE" ]] || die "manca il worktree $WORKTREE: lanciare prima '$0 sync'"
  local db_url db_name docs_src
  db_url="$(env_value DATABASE_URL)"
  [[ -n "$db_url" ]] || die "DATABASE_URL vuoto in $ENV_FILE"
  db_name="${db_url##*/}"
  db_name="${db_name%%\?*}"
  # Guardia: il test non deve mai scrivere sul database della produzione.
  [[ "$db_name" != "counselorbot" ]] || die "DATABASE_URL punta al database di produzione 'counselorbot'"
  docs_src="$(env_value RESEARCH_DOCS_SRC)"
  [[ -d "$docs_src" ]] || die "RESEARCH_DOCS_SRC non è una cartella: '$docs_src'"
}

resolve_ref() {
  local entry="$1" branch
  if [[ "$entry" == pr:* ]]; then
    branch="$(gh pr view "${entry#pr:}" --json headRefName -q .headRefName)" \
      || die "PR ${entry#pr:} non trovata"
  else
    branch="$entry"
  fi
  if git -C "$WORKTREE" rev-parse --verify -q "origin/$branch" >/dev/null; then
    echo "origin/$branch"
  elif git -C "$WORKTREE" rev-parse --verify -q "$branch" >/dev/null; then
    echo "$branch"
  else
    die "ramo '$branch' ($entry) non trovato"
  fi
}

cmd_sync() {
  git -C "$MAIN_DIR" fetch origin --prune
  if [[ ! -d "$WORKTREE" ]]; then
    git -C "$MAIN_DIR" worktree add --detach "$WORKTREE" origin/main
  fi
  [[ -z "$(git -C "$WORKTREE" status --porcelain)" ]] \
    || die "il worktree $WORKTREE ha modifiche locali: sistemarle a mano"
  git -C "$WORKTREE" checkout -B "$BRANCH" origin/main

  local line entry ref
  while IFS= read -r line || [[ -n "$line" ]]; do
    entry="${line%%#*}"
    entry="$(echo "$entry" | xargs)"
    [[ -n "$entry" ]] || continue
    ref="$(resolve_ref "$entry")"
    echo "--> fondo $ref ($entry)"
    if ! git -C "$WORKTREE" merge --no-ff --no-edit "$ref"; then
      git -C "$WORKTREE" merge --abort || true
      die "conflitto fondendo $ref: test-env lasciato su main + rami precedenti"
    fi
  done < "$BRANCHES_FILE"

  echo "test-env pronto in $WORKTREE: $(git -C "$WORKTREE" log -1 --format='%h %s')"
  echo "Per applicarlo: $0 rebuild"
}

case "${1:-}" in
  sync)
    cmd_sync
    ;;
  up)
    check_env
    compose up -d
    ;;
  rebuild)
    check_env
    compose build
    compose up -d --force-recreate
    ;;
  down)
    check_env
    compose down
    ;;
  status)
    check_env
    compose ps
    echo "test-env: $(git -C "$WORKTREE" log -1 --format='%h %s (%cr)')"
    ;;
  *)
    echo "Uso: $0 {sync|up|down|rebuild|status}" >&2
    exit 1
    ;;
esac
