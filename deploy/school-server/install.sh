#!/usr/bin/env bash
# First installation of the school server (#212): generate .env.school with
# random secrets, build and start the stack, then run the end-to-end health
# check. Never overwrites an existing .env.school. No sudo: binding ports 80/443
# is the only privileged step and stays with the operator.
set -euo pipefail
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

SCHOOL_DOMAIN=${SCHOOL_DOMAIN:-${1:-}}

if [ ! -f "$ENV_FILE" ]; then
    if [ -z "$SCHOOL_DOMAIN" ]; then
        echo "Indica il dominio della scuola: ./install.sh scuola.example.org" >&2
        echo "Il DNS A/AAAA del dominio deve già puntare a questo server." >&2
        exit 1
    fi
    umask 077
    cat > "$ENV_FILE" <<EOF
# Generato da install.sh — NON committare. Contiene segreti (#212).
POSTGRES_USER=counselorbot
POSTGRES_PASSWORD=$(openssl rand -hex 24)
POSTGRES_DB=counselorbot
COUNSELORBOT_FRONTEND_SECRET=$(openssl rand -hex 32)
COUNSELORBOT_PUBLIC_ORIGIN=${COUNSELORBOT_PUBLIC_ORIGIN:-https://$SCHOOL_DOMAIN}
SCHOOL_DOMAIN=$SCHOOL_DOMAIN
SCHOOL_SITE_ADDRESS=${SCHOOL_SITE_ADDRESS:-$SCHOOL_DOMAIN}
CADDY_AUTO_HTTPS_DIRECTIVE=${CADDY_AUTO_HTTPS_DIRECTIVE:-}
CADDY_HTTP_PORT=${CADDY_HTTP_PORT:-80}
CADDY_HTTPS_PORT=${CADDY_HTTPS_PORT:-443}
CADDY_BIND=${CADDY_BIND:-0.0.0.0}
BACKUP_KEEP=${BACKUP_KEEP:-14}
PRIVACY_LOCAL_HOSTS=${PRIVACY_LOCAL_HOSTS:-host.docker.internal}
EOF
    echo "Creato $ENV_FILE (segreti casuali)."
else
    echo "Uso $ENV_FILE esistente (non lo sovrascrivo)."
fi

compose up -d --build --wait --wait-timeout 600
wait_for_health 300

echo
if compose exec -T backend python -m backend.privacy.diagnostics; then
    echo "Privacy gateway: host Ollama e modello NER verificati."
else
    echo "ATTENZIONE: diagnostica privacy fallita — le chat verso provider esterni" >&2
    echo "restano bloccate finché non sistemi la configurazione:" >&2
    echo "  - Ollama deve essere locale: imposta OLLAMA_BASE_URL e aggiungi il suo host" >&2
    echo "    a PRIVACY_LOCAL_HOSTS in $ENV_FILE (default: host.docker.internal)." >&2
    echo "  - Installa il modello NER: ollama pull <pii_ner_model> (default qwen3:0.6b)." >&2
fi

echo
echo "Server di scuola pronto: $(env_get COUNSELORBOT_PUBLIC_ORIGIN)"
echo "Primo admin d'istituto (la password viene chiesta da terminale):"
echo "  cd deploy/school-server && docker compose --env-file .env.school -f docker-compose.school.yml \\"
echo "    exec backend python -m backend.manage create-admin --username dirigente"
echo
echo "Backup pianificato suggerito (cron, nessun sudo):"
echo "  ./deploy/school-server/backup.sh"
