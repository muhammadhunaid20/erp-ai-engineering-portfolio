#!/usr/bin/env bash
# Create the optional Odoo 20 development stack from nothing on a fresh machine.
# It refuses to run when its database already exists; it never drops or replaces data.
set -Eeuo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ENV_FILE="${DEPLOYMENT_ENV_FILE:-deployment/.env}"
NETWORK="${AI_SHARED_NETWORK:-ai_shared}"
DB_NAME="odoo20_ai_test"

for tool in docker openssl curl; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: $tool is required." >&2; exit 1; }
done
docker compose version >/dev/null

# Check first, before any file or network is created. Compose needs values only to parse the file.
if [[ -n "$(POSTGRES_PASSWORD=unused ODOO_DB_USER=unused ODOO_DB_PASSWORD=unused \
    docker compose -f deployment/compose.yaml ps --all --quiet)" ]]; then
  echo "ERROR: This Compose project already has containers. Nothing was changed." >&2
  echo "To change the runtime login of an existing stack, use deployment/provision-odoo-runtime-role.sh." >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  {
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'ODOO_DB_USER=ai_odoo_app\n'
    printf 'ODOO_DB_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'ODOO_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 16)"
  } > "$ENV_FILE"
  echo "Created $ENV_FILE with random passwords (private; never commit it)."
fi

read_env_value() {
  awk -F= -v key="$1" '$1 == key {sub(/^[^=]*=/, ""); print; exit}' "$ENV_FILE"
}
APP_PASSWORD="$(read_env_value ODOO_DB_PASSWORD)"
ADMIN_LOGIN_PASSWORD="$(read_env_value ODOO_ADMIN_PASSWORD)"
for value in "$(read_env_value POSTGRES_PASSWORD)" "$APP_PASSWORD" "$ADMIN_LOGIN_PASSWORD"; do
  if [[ ! "$value" =~ ^[A-Za-z0-9_-]{16,}$ || "$value" == replace_with_* ]]; then
    echo "ERROR: $ENV_FILE needs POSTGRES_PASSWORD, ODOO_DB_PASSWORD and ODOO_ADMIN_PASSWORD" >&2
    echo "(16 or more letters, digits, '-' or '_'). Remove the file to have them generated." >&2
    exit 1
  fi
done
if [[ "$(read_env_value ODOO_DB_USER)" != "ai_odoo_app" ]]; then
  echo "ERROR: ODOO_DB_USER must be ai_odoo_app in $ENV_FILE." >&2
  exit 1
fi
PORT="${ODOO_PORT:-$(read_env_value ODOO_PORT)}"
PORT="${PORT:-8069}"

dc() {
  docker compose --env-file "$ENV_FILE" -f deployment/compose.yaml "$@"
}
admin_sql() {
  dc exec -T db psql -X -q -v ON_ERROR_STOP=1 -U odoo "$@"
}

docker network inspect "$NETWORK" >/dev/null 2>&1 || docker network create "$NETWORK" >/dev/null
dc config --quiet
dc up -d --wait db

if [[ "$(admin_sql -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname = '$DB_NAME'")" != "0" ]]; then
  echo "ERROR: Database $DB_NAME already exists in the reused volume; it was not changed." >&2
  echo "To change its runtime login, use deployment/provision-odoo-runtime-role.sh." >&2
  exit 1
fi

echo "===== Create the database, restricted login and knowledge tables ====="
admin_sql -d postgres -c "CREATE DATABASE $DB_NAME"
{
  printf "\\set app_password '%s'\n" "$APP_PASSWORD"
  cat <<'SQL'
SELECT 'CREATE ROLE ai_odoo_app' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_odoo_app') \gexec
ALTER ROLE ai_odoo_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD :'app_password';
GRANT CONNECT, TEMPORARY ON DATABASE odoo20_ai_test TO ai_odoo_app;
GRANT USAGE, CREATE ON SCHEMA public TO ai_odoo_app;
SQL
} | admin_sql -d "$DB_NAME"
admin_sql -d "$DB_NAME" < ai-platform/mcp/migrations/001_knowledge_and_audit.sql

echo "===== Install AI Odoo 20 as the restricted login ====="
dc run --rm --no-deps -T web odoo -d "$DB_NAME" -i ai_odoo20,stock_account \
  --without-demo --stop-after-init --log-level=warn < /dev/null
{
  printf 'password = "%s"\n' "$ADMIN_LOGIN_PASSWORD"
  cat <<'PY'
env.ref("base.user_admin").password = password
env.cr.commit()
PY
} | dc run --rm --no-deps -T web odoo shell -d "$DB_NAME" --log-level=warn

echo "===== Start Odoo ====="
dc up -d web
for attempt in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:$PORT/web/login" >/dev/null 2>&1; then
    echo "PASS: Odoo 20 with AI Odoo 20 is ready at http://127.0.0.1:$PORT"
    echo "Sign in as 'admin'; the password is ODOO_ADMIN_PASSWORD in $ENV_FILE."
    exit 0
  fi
  sleep 2
done
echo "ERROR: Odoo did not become ready. Check: docker compose -f deployment/compose.yaml logs web" >&2
exit 1
