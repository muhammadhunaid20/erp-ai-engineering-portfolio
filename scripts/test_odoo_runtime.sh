#!/usr/bin/env bash
# Install an Odoo adapter into a disposable Odoo/PostgreSQL database and run
# the addon's framework tests. This never mounts or touches a user's ERP data.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT/deployment/tests/odoo-runtime.compose.yaml"
ODOO_VERSION="${ODOO_VERSION:-20.0}"
case "$ODOO_VERSION" in
  19.0) ODOO_ADDON="${ODOO_ADDON:-ai_odoo19}" ;;
  20.0) ODOO_ADDON="${ODOO_ADDON:-ai_odoo20}" ;;
  *)
    printf 'Unsupported ODOO_VERSION=%s (supported runtime harness: 19.0 or 20.0)\n' "$ODOO_VERSION" >&2
    exit 2
    ;;
esac

case "$ODOO_ADDON" in
  ai_odoo19|ai_odoo20) ;;
  *)
    printf 'Unsupported ODOO_ADDON=%s\n' "$ODOO_ADDON" >&2
    exit 2
    ;;
esac

if [[ "$ODOO_VERSION" == "19.0" && "$ODOO_ADDON" != "ai_odoo19" ]] ||
   [[ "$ODOO_VERSION" == "20.0" && "$ODOO_ADDON" != "ai_odoo20" ]]; then
  printf 'ERP adapter version and Odoo image version must match.\n' >&2
  exit 2
fi

if ! command -v docker >/dev/null 2>&1; then
  printf 'Docker is required. Install/start Docker Engine or Docker Desktop.\n' >&2
  exit 2
fi
docker compose version >/dev/null

PROJECT="ai-odoo-runtime-${ODOO_VERSION//./}"
ODOO_INIT_MODULES="$ODOO_ADDON"
ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
MILESTONE1_BASE_SHA="${MILESTONE1_BASE_SHA:-}"
PREVIOUS_ADDON_ROOT=""
PREVIOUS_ADDON_PATH=""
if [[ "$ODOO_ADDON" == "ai_odoo20" ]]; then
  ODOO_INIT_MODULES="$ODOO_ADDON,stock_account"
fi
compose() {
  ODOO_VERSION="$ODOO_VERSION" ODOO_ADDON="$ODOO_ADDON" \
    ODOO_INIT_MODULES="$ODOO_INIT_MODULES" \
    ODOO_ADDON_PATH="$ODOO_ADDON_PATH" \
    docker compose --project-name "$PROJECT" -f "$COMPOSE_FILE" "$@"
}
run_odoo_cli() {
  compose run --rm --no-deps -T odoo-test odoo "$@"
}
cleanup() {
  compose down --volumes --remove-orphans >/dev/null 2>&1 || true
  if [[ -n "$PREVIOUS_ADDON_ROOT" ]]; then
    rm -rf "$PREVIOUS_ADDON_ROOT"
  fi
}
trap cleanup EXIT INT TERM

pull_with_retry() {
  local image="$1"
  local attempt
  for attempt in 1 2 3; do
    if docker pull "$image"; then
      return 0
    fi
    if [[ "$attempt" -lt 3 ]]; then
      printf 'Image pull failed for %s (attempt %s/3); retrying after a short delay...\n' "$image" "$attempt" >&2
      sleep 5
    fi
  done
  printf 'Unable to pull required image after 3 attempts: %s\n' "$image" >&2
  return 1
}

printf 'Validating disposable Odoo %s runtime harness for %s...\n' "$ODOO_VERSION" "$ODOO_ADDON"
compose config -q
# Retry transient registry/network failures before Compose starts the disposable DB.
pull_with_retry pgvector/pgvector:pg16
pull_with_retry "odoo:$ODOO_VERSION"
compose up -d --wait db
if [[ "$ODOO_ADDON" == "ai_odoo20" ]]; then
  printf 'Creating the disposable Odoo database as its non-superuser application role...\n'
  compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c \
    "CREATE DATABASE ai_odoo_runtime OWNER odoo;"
  printf 'Applying the shared knowledge schema as the database administrator...\n'
  compose exec -T db psql -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -f /opt/ai-knowledge-migration.sql
  compose exec -T db psql -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -c \
    "GRANT CONNECT ON DATABASE ai_odoo_runtime TO ai_rag_mcp; \
     GRANT USAGE ON SCHEMA public TO ai_rag_mcp; \
     GRANT SELECT ON ai_knowledge_chunks TO odoo; \
     GRANT SELECT, INSERT, DELETE ON ai_knowledge_chunks TO ai_rag_mcp; \
     GRANT USAGE, SELECT ON SEQUENCE ai_knowledge_chunks_id_seq TO ai_rag_mcp; \
     GRANT SELECT, INSERT ON ai_tool_audit TO ai_rag_mcp; \
     GRANT USAGE, SELECT ON SEQUENCE ai_tool_audit_id_seq TO ai_rag_mcp;"
  printf 'Seeding one approved shared chunk for the Odoo RAG integration test...\n'
  compose exec -T db psql -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -c \
    "INSERT INTO ai_knowledge_chunks \
       (project_key, company_id, shared_approved, source, content, embedding, metadata, content_sha256, chunk_index) \
     VALUES \
       ('project_a', NULL, TRUE, 'milestone-1-approved-policy.md', \
        'Milestone 1 approved shared policy.', \
        ('[1,' || repeat('0,', 766) || '0]')::vector, \
        '{}'::jsonb, repeat('e', 64), 0);"
fi
if [[ "$ODOO_ADDON" == "ai_odoo20" && -n "$MILESTONE1_BASE_SHA" ]]; then
  printf 'Preparing the previous supported AI Odoo 20 addon revision for upgrade testing...\n'
  if ! git cat-file -e "$MILESTONE1_BASE_SHA^{commit}" 2>/dev/null; then
    git fetch --no-tags origin "$MILESTONE1_BASE_SHA"
  fi
  PREVIOUS_ADDON_ROOT="$(mktemp -d)"
  git archive "$MILESTONE1_BASE_SHA" applications/odoo/ai_odoo20 | tar -x -C "$PREVIOUS_ADDON_ROOT"
  PREVIOUS_ADDON_PATH="$PREVIOUS_ADDON_ROOT/applications/odoo/ai_odoo20"
  if [[ ! -f "$PREVIOUS_ADDON_PATH/__manifest__.py" ]]; then
    printf 'Could not extract the previous AI Odoo 20 addon revision.\n' >&2
    exit 1
  fi
  ODOO_ADDON_PATH="$PREVIOUS_ADDON_PATH"
  printf 'Installing the previous supported addon version before upgrade...\n'
  run_odoo_cli \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --init="$ODOO_INIT_MODULES" --stop-after-init --without-demo=all \
    --max-cron-threads=0 --workers=0 --log-level=warn
else
  ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
  printf 'Installing addon and running framework tests...\n'
  compose run --rm --no-deps odoo-test
fi
if [[ "$ODOO_ADDON" == "ai_odoo20" ]]; then
  printf 'Creating an application record before upgrade...\n'
  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
record = env["ai.odoo20.workspace"].create({
    "name": "milestone-1-upgrade-sentinel",
    "prompt": "Disposable upgrade preservation check",
})
env.cr.commit()
assert record.id
PY

  printf 'Creating a disposable PostgreSQL backup for rollback verification...\n'
  compose exec -T db pg_dump -U postgres -Fc -d ai_odoo_runtime -f /tmp/ai_odoo_runtime_before_lifecycle.dump

  printf 'Verifying upgrade to the current AI Odoo 20 addon revision preserves application data...\n'
  ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
  run_odoo_cli \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --update=ai_odoo20 --test-enable --test-tags=/ai_odoo20 \
    --stop-after-init --without-demo=all \
    --max-cron-threads=0 --workers=0 --log-level=test

  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
record = env["ai.odoo20.workspace"].search([
    ("name", "=", "milestone-1-upgrade-sentinel")
], limit=1)
assert record
assert record.conversation_id
env.cr.execute("SELECT to_regclass('public.ai_knowledge_chunks')")
assert env.cr.fetchone()[0] == "ai_knowledge_chunks"
PY

  printf 'Verifying addon uninstall and clean reinstall...\n'
  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
module = env["ir.module.module"].search([("name", "=", "ai_odoo20")], limit=1)
assert module.state == "installed"
module.button_immediate_uninstall()
PY

  run_odoo_cli \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --init=ai_odoo20 --stop-after-init --without-demo=all \
    --max-cron-threads=0 --workers=0 --log-level=warn

  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
module = env["ir.module.module"].search([("name", "=", "ai_odoo20")], limit=1)
assert module.state == "installed"
assert env["ai.odoo20.workspace"].search_count([
    ("name", "=", "milestone-1-upgrade-sentinel")
]) == 0
env.cr.execute("SELECT to_regclass('public.ai_knowledge_chunks')")
assert env.cr.fetchone()[0] == "ai_knowledge_chunks"
PY

  printf 'Restoring the pre-upgrade backup into a separate rollback database...\n'
  compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c \
    "CREATE DATABASE ai_odoo_runtime_rollback OWNER odoo;"
  compose exec -T db pg_restore --exit-on-error -U postgres -d ai_odoo_runtime_rollback /tmp/ai_odoo_runtime_before_lifecycle.dump
  if [[ -n "$PREVIOUS_ADDON_PATH" ]]; then
    ODOO_ADDON_PATH="$PREVIOUS_ADDON_PATH"
  else
    ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
  fi
  run_odoo_cli shell \
    --database=ai_odoo_runtime_rollback --db_host=db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
assert env["ai.odoo20.workspace"].search_count([
    ("name", "=", "milestone-1-upgrade-sentinel")
]) == 1
env.cr.execute("SELECT to_regclass('public.ai_knowledge_chunks')")
assert env.cr.fetchone()[0] == "ai_knowledge_chunks"
PY

  printf 'Verifying project/company RLS using the separate non-owner MCP role...\n'
  compose exec -T db psql -U ai_rag_mcp -d ai_odoo_runtime -v ON_ERROR_STOP=1 -f /opt/verify-rag-rls.sql
  printf 'PASS: %s installed, Odoo RAG retrieval and framework tests passed, and PostgreSQL RLS checks passed.\n' "$ODOO_ADDON"
fi
if [[ "$ODOO_ADDON" != "ai_odoo20" ]]; then
  printf 'PASS: %s installed and its enabled framework tests completed on Odoo %s.\n' "$ODOO_ADDON" "$ODOO_VERSION"
fi
