#!/usr/bin/env bash
# Provision a non-superuser Odoo runtime role without replacing the database.
# Run from the repository root after copying deployment/.env.example to deployment/.env.
set -Eeuo pipefail
# Backups and environment files contain private data.
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

COMPOSE_FILE="deployment/compose.yaml"
ENV_FILE="${DEPLOYMENT_ENV_FILE:-deployment/.env}"
DB_NAME="odoo20_ai_test"
APP_ROLE="ai_odoo_app"
BACKUP_FILE="$HOME/odoo20-before-runtime-role-$(date +%Y%m%d-%H%M%S).dump"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: $ENV_FILE is missing. Copy deployment/.env.example and set both passwords."
  exit 1
fi
if ! command -v openssl >/dev/null 2>&1; then
  echo "ERROR: openssl is required to generate a strong runtime password."
  exit 1
fi

# Read the simple KEY=value format used by deployment/.env without sourcing it.
read_env_value() {
  local key="$1"
  awk -F= -v key="$key" '$1 == key {sub(/^[^=]*=/, ""); print; exit}' "$ENV_FILE"
}
ADMIN_PASSWORD="$(read_env_value POSTGRES_PASSWORD)"
if [[ -z "$ADMIN_PASSWORD" || "$ADMIN_PASSWORD" == replace_with_* ]]; then
  echo "ERROR: Set a real POSTGRES_PASSWORD in $ENV_FILE first."
  exit 1
fi

ODOO_PORT_VALUE="$(read_env_value ODOO_PORT)"
LOGIN_URL="http://127.0.0.1:${ODOO_PORT:-${ODOO_PORT_VALUE:-8069}}/web/login"

APP_PASSWORD="$(openssl rand -hex 32)"
chmod 600 "$ENV_FILE"
ENV_BACKUP_FILE="$ENV_FILE.backup.$(date +%Y%m%d-%H%M%S)"
cp "$ENV_FILE" "$ENV_BACKUP_FILE"
DB_CHANGES_STARTED=0
ROLE_READY=0

cleanup() {
  if [[ "$DB_CHANGES_STARTED" == "0" ]]; then
    cp "$ENV_BACKUP_FILE" "$ENV_FILE"
    chmod 600 "$ENV_FILE"
    echo "Restored the previous deployment/.env; no database role conversion was started."
  fi
  if [[ "$ROLE_READY" == "1" ]]; then
    dc up -d web >/dev/null 2>&1 || true
  else
    echo "WARNING: Odoo web was not restarted automatically. Review the error and backup before proceeding."
  fi
}
trap cleanup EXIT

# Update/add only the runtime variables while preserving the admin credential.
tmp_file="$(mktemp)"
# The password travels in the environment or on stdin, never as a process argument.
APP_ROLE="$APP_ROLE" APP_PASSWORD="$APP_PASSWORD" awk '
  BEGIN { user=ENVIRON["APP_ROLE"]; pass=ENVIRON["APP_PASSWORD"]; user_done=0; pass_done=0 }
  /^ODOO_DB_USER=/ { if (!user_done) print "ODOO_DB_USER=" user; user_done=1; next }
  /^ODOO_DB_PASSWORD=/ { if (!pass_done) print "ODOO_DB_PASSWORD=" pass; pass_done=1; next }
  { print }
  END {
    if (!user_done) print "ODOO_DB_USER=" user
    if (!pass_done) print "ODOO_DB_PASSWORD=" pass
  }
' "$ENV_FILE" > "$tmp_file"
install -m 600 "$tmp_file" "$ENV_FILE"
rm -f "$tmp_file"

dc() {
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"
}

echo "===== Validate Compose configuration ====="
dc config --quiet

echo "===== Preflight RAG ownership and RLS before stopping Odoo ====="
dc exec -T db psql -X -v ON_ERROR_STOP=1 -U odoo -d "$DB_NAME" <<'SQL'
DO $preflight$
DECLARE
  valid_rag_tables INTEGER;
  owner_login BOOLEAN;
  owner_superuser BOOLEAN;
  owner_createdb BOOLEAN;
  owner_createrole BOOLEAN;
  owner_bypassrls BOOLEAN;
  mcp_role_valid BOOLEAN;
BEGIN
  SELECT count(*) INTO valid_rag_tables
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  JOIN pg_roles r ON r.oid = c.relowner
  WHERE n.nspname = 'public'
    AND c.relname IN ('ai_knowledge_chunks', 'ai_tool_audit')
    AND r.rolname = 'ai_rag_owner'
    AND c.relrowsecurity
    AND c.relforcerowsecurity;

  SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
    INTO owner_login, owner_superuser, owner_createdb, owner_createrole, owner_bypassrls
    FROM pg_roles WHERE rolname = 'ai_rag_owner';

  SELECT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'ai_rag_mcp'
      AND rolcanlogin
      AND NOT rolsuper
      AND NOT rolcreatedb
      AND NOT rolcreaterole
      AND NOT rolbypassrls
  ) OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_rag_mcp')
  INTO mcp_role_valid;  -- The MCP service and its login are optional.

  IF valid_rag_tables <> 2
     OR owner_login IS DISTINCT FROM FALSE
     OR owner_superuser IS DISTINCT FROM FALSE
     OR owner_createdb IS DISTINCT FROM FALSE
     OR owner_createrole IS DISTINCT FROM FALSE
     OR owner_bypassrls IS DISTINCT FROM FALSE
     OR mcp_role_valid IS DISTINCT FROM TRUE THEN
    RAISE EXCEPTION 'RAG owner/MCP role/RLS preflight failed; Odoo was not stopped or changed';
  END IF;
END
$preflight$;
SQL

echo "===== Create a fresh database backup ====="
dc exec -T db pg_dump -U odoo -d "$DB_NAME" -Fc > "$BACKUP_FILE"
test -s "$BACKUP_FILE"
echo "Backup saved: $BACKUP_FILE"

# From this point onward PostgreSQL role state may change. Keep the newly
# generated runtime credential in deployment/.env on failure so the operator
# can recover using the backup; do not restore a stale pre-provisioning file.
DB_CHANGES_STARTED=1

echo "===== Harden existing RAG role attributes after backup ====="
dc exec -T db psql -X -v ON_ERROR_STOP=1 -U odoo -d "$DB_NAME" -c "
ALTER ROLE ai_rag_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO ai_rag_owner;
"
if [[ "$(dc exec -T db psql -X -U odoo -d "$DB_NAME" -Atc "SELECT 1 FROM pg_roles WHERE rolname = 'ai_rag_mcp'")" == "1" ]]; then
  dc exec -T db psql -X -v ON_ERROR_STOP=1 -U odoo -d "$DB_NAME" -c \
    "ALTER ROLE ai_rag_mcp LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;"
fi

echo "===== Stop Odoo before transferring application table ownership ====="
dc stop web

echo "===== Provision restricted runtime role and grants ====="
{ printf "\\set app_password '%s'\n" "$APP_PASSWORD"; cat <<'SQL'
SELECT format(
  'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD %L',
  :'app_role', :'app_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_role')
\gexec

ALTER ROLE ai_odoo_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD :'app_password';

-- Transfer Odoo application relations only. Do not transfer ownership of the
-- pgvector extension or its member objects to the runtime application login.
DO $ownership$
DECLARE
  item RECORD;
BEGIN
  FOR item IN
    SELECT c.relkind, n.nspname, c.relname, c.oid
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relowner = 'odoo'::regrole
      AND n.nspname = 'public'
      AND c.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')
      AND NOT EXISTS (
        SELECT 1
        FROM pg_depend d
        WHERE d.classid = 'pg_class'::regclass
          AND d.objid = c.oid
          AND d.deptype = 'e'
      )
    ORDER BY CASE c.relkind
      WHEN 'r' THEN 1 WHEN 'p' THEN 1 WHEN 'v' THEN 2
      WHEN 'm' THEN 3 WHEN 'f' THEN 4 WHEN 'S' THEN 5 ELSE 6
    END
  LOOP
    IF item.relkind = 'S' THEN
      EXECUTE format('ALTER SEQUENCE %I.%I OWNER TO ai_odoo_app', item.nspname, item.relname);
    ELSIF item.relkind = 'v' THEN
      EXECUTE format('ALTER VIEW %I.%I OWNER TO ai_odoo_app', item.nspname, item.relname);
    ELSIF item.relkind = 'm' THEN
      EXECUTE format('ALTER MATERIALIZED VIEW %I.%I OWNER TO ai_odoo_app', item.nspname, item.relname);
    ELSIF item.relkind = 'f' THEN
      EXECUTE format('ALTER FOREIGN TABLE %I.%I OWNER TO ai_odoo_app', item.nspname, item.relname);
    ELSE
      EXECUTE format('ALTER TABLE %I.%I OWNER TO ai_odoo_app', item.nspname, item.relname);
    END IF;
  END LOOP;
END $ownership$;
GRANT CONNECT, TEMPORARY ON DATABASE odoo20_ai_test TO ai_odoo_app;
GRANT USAGE, CREATE ON SCHEMA public TO ai_odoo_app;
GRANT SELECT ON TABLE ai_knowledge_chunks TO ai_odoo_app;

DO $$
BEGIN
  IF (
    SELECT count(*)
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    JOIN pg_roles r ON r.oid = c.relowner
    WHERE n.nspname = 'public'
      AND c.relname IN ('ai_knowledge_chunks', 'ai_tool_audit')
      AND r.rolname = 'ai_rag_owner'
  ) <> 2 THEN
    RAISE EXCEPTION 'Both RAG tables must remain owned by ai_rag_owner; refusing to continue';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'ai_odoo_app'
      AND rolcanlogin
      AND NOT rolsuper
      AND NOT rolcreatedb
      AND NOT rolcreaterole
      AND NOT rolbypassrls
  ) THEN
    RAISE EXCEPTION 'ai_odoo_app is missing or has unexpected role privileges';
  END IF;
  IF NOT has_database_privilege('ai_odoo_app', 'odoo20_ai_test', 'CONNECT')
     OR NOT has_database_privilege('ai_odoo_app', 'odoo20_ai_test', 'TEMPORARY')
     OR has_database_privilege('ai_odoo_app', 'odoo20_ai_test', 'CREATE')
     OR NOT has_table_privilege('ai_odoo_app', 'ai_knowledge_chunks', 'SELECT')
     OR has_table_privilege('ai_odoo_app', 'ai_knowledge_chunks', 'INSERT')
     OR has_table_privilege('ai_odoo_app', 'ai_knowledge_chunks', 'UPDATE')
     OR has_table_privilege('ai_odoo_app', 'ai_knowledge_chunks', 'DELETE')
     OR has_table_privilege('ai_odoo_app', 'ai_tool_audit', 'SELECT') THEN
    RAISE EXCEPTION 'ai_odoo_app must have read-only knowledge access and no shared audit access';
  END IF;
END $$;
SQL
} | dc exec -T db psql -X -v ON_ERROR_STOP=1 -U odoo -d "$DB_NAME" -v app_role="$APP_ROLE"

echo "===== Verify the restricted login can authenticate ====="
printf '%s\n' "$APP_PASSWORD" | dc exec -T db sh -c '
  IFS= read -r PGPASSWORD; export PGPASSWORD
  exec psql -X -v ON_ERROR_STOP=1 -h 127.0.0.1 -U "$1" -d "$2" -c "SELECT current_user, current_database();"
' sh "$APP_ROLE" "$DB_NAME"

echo "===== Verify runtime role flags and RAG ownership ====="
dc exec -T db psql -X -v ON_ERROR_STOP=1 -U odoo -d "$DB_NAME" -c "
SELECT rolname, rolinherit, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
FROM pg_roles WHERE rolname IN ('odoo','ai_odoo_app','ai_rag_owner','ai_rag_mcp');
SELECT c.relname, pg_get_userbyid(c.relowner) AS owner,
       c.relrowsecurity, c.relforcerowsecurity
FROM pg_class c
WHERE c.relname IN ('ai_knowledge_chunks','ai_tool_audit');
"

echo "===== Upgrade addon using the restricted runtime account ====="
dc run --rm --no-deps web odoo -d "$DB_NAME" -u ai_odoo20 --stop-after-init

echo "===== Start Odoo with the restricted runtime account ====="
dc up -d web
ROLE_READY=1
trap - EXIT

echo "===== Verify Odoo is using the restricted PostgreSQL login ====="
dc exec -T web python3 - <<'PY'
import os
import psycopg2

connection = psycopg2.connect(
    host=os.environ["HOST"],
    port=5432,
    dbname="odoo20_ai_test",
    user=os.environ["USER"],
    password=os.environ["PASSWORD"],
    connect_timeout=10,
)
try:
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT current_user, r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolbypassrls
            FROM pg_roles r WHERE r.rolname = current_user
        """)
        role = cursor.fetchone()
        assert role and role[0] == "ai_odoo_app" and role[1:] == (False, False, False, False), role
        cursor.execute("""
            SELECT has_database_privilege(current_user, current_database(), 'CONNECT'),
                   has_database_privilege(current_user, current_database(), 'TEMPORARY'),
                   has_database_privilege(current_user, current_database(), 'CREATE'),
                   has_table_privilege(current_user, 'ai_knowledge_chunks', 'SELECT'),
                   has_table_privilege(current_user, 'ai_knowledge_chunks', 'INSERT'),
                   has_table_privilege(current_user, 'ai_knowledge_chunks', 'UPDATE'),
                   has_table_privilege(current_user, 'ai_knowledge_chunks', 'DELETE')
        """)
        grants = cursor.fetchone()
        assert grants == (True, True, False, True, False, False, False), grants
        cursor.execute("""
            SELECT count(*)
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_roles r ON r.oid = c.relowner
            WHERE n.nspname = 'public'
              AND c.relname IN ('ai_knowledge_chunks', 'ai_tool_audit')
              AND r.rolname = 'ai_rag_owner'
              AND c.relrowsecurity AND c.relforcerowsecurity
        """)
        assert cursor.fetchone()[0] == 2, "RAG ownership/RLS verification failed"
    print("PASS: Odoo connected as ai_odoo_app; database and RAG privileges are restricted.")
finally:
    connection.close()
PY

echo "===== Verify live Ollama chat and 768-dimensional embedding from Odoo ====="
dc exec -T web python3 - <<'PY'
import json
import math
import urllib.request

def post(path, payload):
    request = urllib.request.Request(
        "http://ollama:11434" + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))

chat = post("/api/generate", {
    "model": "qwen2.5:1.5b",
    "prompt": "Reply with a short greeting confirming the AI service is available.",
    "stream": False,
    "options": {"temperature": 0},
})
assert isinstance(chat.get("response"), str) and chat["response"].strip(), "Ollama chat inference returned no text"

embedding = post("/api/embed", {
    "model": "nomic-embed-text",
    "input": ["AI Odoo 20 Milestone 1 embedding smoke test"],
})
vectors = embedding.get("embeddings")
assert isinstance(vectors, list) and len(vectors) == 1, "Ollama embedding response is invalid"
vector = vectors[0]
assert isinstance(vector, list) and len(vector) == 768, "Expected a 768-dimensional embedding"
assert all(math.isfinite(float(value)) for value in vector), "Embedding contains invalid numeric values"
print("PASS: qwen2.5:1.5b inference and nomic-embed-text 768-dimensional embedding.")
PY

echo "===== Wait for the Odoo login endpoint ====="
for attempt in $(seq 1 60); do
  if curl -fsS "$LOGIN_URL" >/dev/null; then
    break
  fi
  sleep 2
done
if ! curl -fsS "$LOGIN_URL" >/dev/null; then
  echo "ERROR: Odoo web container is running but /web/login did not become ready."
  exit 1
fi

echo "===== Runtime role provisioning completed ====="
echo "Database backup: $BACKUP_FILE"
echo "Runtime login: $APP_ROLE"
echo "The bootstrap role 'odoo' remains an administrator; do not use it for the web service."
