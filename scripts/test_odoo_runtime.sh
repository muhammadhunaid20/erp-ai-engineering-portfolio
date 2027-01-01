#!/usr/bin/env bash
# Install an Odoo adapter into a disposable Odoo/PostgreSQL database and run
# the addon's framework tests. This never mounts or touches a user's ERP data.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT/deployment/tests/odoo-runtime.compose.yaml"
ODOO_VERSION="${ODOO_VERSION:-20.0}"
ODOO_ADDON="${ODOO_ADDON:-ai_odoo20}"
if [[ "$ODOO_VERSION" != "20.0" || "$ODOO_ADDON" != "ai_odoo20" ]]; then
  printf 'Milestone 1 runtime harness is restricted to AI Odoo 20 (ODOO_VERSION=20.0, ODOO_ADDON=ai_odoo20).\\n' >&2
  exit 2
fi

if ! command -v docker >/dev/null 2>&1; then
  printf 'Docker is required. Install/start Docker Engine or Docker Desktop.\n' >&2
  exit 2
fi
docker compose version >/dev/null

# Always generated, never configurable: cleanup removes this project's volumes, so the
# name must not be able to match an existing stack.
PROJECT="ai-odoo-runtime-$$-$RANDOM"
POSTGRES_IMAGE="${POSTGRES_IMAGE:-pgvector/pgvector:pg16}"
ODOO_IMAGE="${ODOO_IMAGE:-odoo:$ODOO_VERSION}"
export POSTGRES_IMAGE ODOO_IMAGE
ODOO_INIT_MODULES="$ODOO_ADDON"
ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
MILESTONE1_BASE_SHA="${MILESTONE1_BASE_SHA:-}"
PREVIOUS_ADDON_ROOT=""
PREVIOUS_ADDON_PATH=""
BROWSER_VENV=""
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
  compose down --volumes --remove-orphans --rmi local >/dev/null 2>&1 || true
  if [[ -n "$PREVIOUS_ADDON_ROOT" ]]; then
    rm -rf "$PREVIOUS_ADDON_ROOT"
  fi
  if [[ -n "$BROWSER_VENV" ]]; then
    rm -rf "$BROWSER_VENV"
  fi
}
trap cleanup EXIT INT TERM

pull_with_retry() {
  local image="$1"
  local attempt
  if [[ -z "${CI:-}" ]] && docker image inspect "$image" >/dev/null 2>&1; then
    return 0
  fi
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
pull_with_retry "$POSTGRES_IMAGE"
pull_with_retry "$ODOO_IMAGE"
compose up -d --wait db
if [[ "$ODOO_ADDON" == "ai_odoo20" ]]; then
  printf 'Creating the disposable Odoo database as its non-superuser application role...\n'
  compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c \
    "CREATE DATABASE ai_odoo_runtime OWNER postgres;"
  compose exec -T db psql -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -c \
    "GRANT CONNECT, TEMPORARY ON DATABASE ai_odoo_runtime TO odoo; \
     GRANT USAGE, CREATE ON SCHEMA public TO odoo;"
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
  printf 'Seeding same-embedding chunks in other scopes for the Odoo RAG isolation test...\n'
  compose exec -T db psql -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -c \
    "INSERT INTO ai_knowledge_chunks \
       (project_key, company_id, shared_approved, source, content, embedding, metadata, content_sha256, chunk_index) \
     SELECT project_key, company_id, shared, source, 'Synthetic scoped policy.', \
            ('[1,' || repeat('0,', 766) || '0]')::vector, '{}'::jsonb, repeat('f', 64), 0 \
       FROM (VALUES ('project_a', 1, FALSE, 'company-private-policy.md'), \
                    ('project_a', 987654, FALSE, 'foreign-company-policy.md'), \
                    ('project_b', NULL, TRUE, 'foreign-project-policy.md')) \
            AS scope(project_key, company_id, shared, source);"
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
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --init="$ODOO_INIT_MODULES" --stop-after-init --without-demo \
    --max-cron-threads=0 --workers=0 --log-level=warn
else
  ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
  printf 'Installing addon and running framework tests...\n'
  compose run --rm --no-deps odoo-test
fi
if [[ "$ODOO_ADDON" == "ai_odoo20" ]]; then
  printf 'Creating an application record before upgrade...\n'
  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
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
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --update=ai_odoo20 --test-enable --test-tags=/ai_odoo20 \
    --stop-after-init --without-demo \
    --max-cron-threads=0 --workers=0 --log-level=test

  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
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
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
module = env["ir.module.module"].search([("name", "=", "ai_odoo20")], limit=1)
assert module.state == "installed"
module.button_immediate_uninstall()
PY

  run_odoo_cli \
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    --init=ai_odoo20 --stop-after-init --without-demo \
    --max-cron-threads=0 --workers=0 --log-level=warn

  run_odoo_cli shell \
    --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 \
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
    --database=ai_odoo_runtime_rollback --db_host=ai-runtime-db --db_port=5432 \
    --db_user=odoo --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
assert env["ai.odoo20.workspace"].search_count([
    ("name", "=", "milestone-1-upgrade-sentinel")
]) == 1
env.cr.execute("SELECT to_regclass('public.ai_knowledge_chunks')")
assert env.cr.fetchone()[0] == "ai_knowledge_chunks"
PY

  printf 'Verifying that the knowledge migration can be applied again without losing documents...\n'
  count_chunks() { compose exec -T db psql -U postgres -d ai_odoo_runtime -At -c "SELECT count(*) FROM ai_knowledge_chunks"; }
  CHUNKS_BEFORE="$(count_chunks)"
  compose exec -T db psql -q -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -f /opt/ai-knowledge-migration.sql
  CHUNKS_AFTER="$(count_chunks)"
  if [[ "$CHUNKS_BEFORE" -lt 1 || "$CHUNKS_BEFORE" != "$CHUNKS_AFTER" ]]; then
    printf 'Re-applying the knowledge migration changed the documents: %s before, %s after.\n' "$CHUNKS_BEFORE" "$CHUNKS_AFTER" >&2
    exit 1
  fi
  printf 'Running the documented embedding-dimension change on the disposable rollback database...\n'
  sed -n '/^BEGIN;$/,/^COMMIT;$/p' "$ROOT/docs/OPERATIONS-RUNBOOK.md" |
    compose exec -T db psql -q -U postgres -d ai_odoo_runtime_rollback -v ON_ERROR_STOP=1 -v dimensions=1024
  EMBEDDING_TYPE="$(compose exec -T db psql -U postgres -d ai_odoo_runtime_rollback -At -c \
    "SELECT format_type(atttypid, atttypmod) FROM pg_attribute WHERE attrelid = 'ai_knowledge_chunks'::regclass AND attname = 'embedding'")"
  if [[ "$EMBEDDING_TYPE" != "vector(1024)" ]]; then
    printf 'The documented dimension change left the column as %s.\n' "$EMBEDDING_TYPE" >&2
    exit 1
  fi
  printf 'Verifying project/company RLS using the separate non-owner MCP role...\n'
  compose exec -T db psql -U ai_rag_mcp -d ai_odoo_runtime -v ON_ERROR_STOP=1 -f /opt/verify-rag-rls.sql
  printf 'Calling the shared MCP tools against the disposable database...\n'
  compose run --rm --build --no-deps -T mcp-test
  printf 'Creating a disposable non-admin user for browser acceptance...\n'
  BROWSER_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  export BROWSER_PASSWORD
  ODOO_ADDON_PATH="$ROOT/applications/odoo/$ODOO_ADDON"
  compose run --rm --no-deps -T odoo-test odoo shell --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432 --db_user=odoo --db_password=odoo-runtime-test --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons <<'PY'
import os
from odoo import Command

company = env.company
second = env["res.company"].search([("name", "=", "AI Browser QA Company B")], limit=1) or \
    env["res.company"].create({"name": "AI Browser QA Company B"})
groups = [env.ref("base.group_user").id, env.ref("stock.group_stock_user").id]
users = env["res.users"].sudo().with_context(no_reset_password=True)
user = users.search([("login", "=", "ai-browser-qa")], limit=1)
values = {
    "name": "AI Odoo 20 Browser QA",
    "login": "ai-browser-qa",
    "email": "ai-browser-qa@example.test",
    "company_id": company.id,
    "company_ids": [Command.set([company.id, second.id])],
    "group_ids": [Command.set(groups)],
}
if user:
    user.write(values)
else:
    user = users.create(values)
user.write({"password": os.environ["BROWSER_PASSWORD"]})
env.cr.commit()
assert user.has_group("base.group_user")
assert not user.has_group("base.group_system")
print("Created non-admin browser acceptance user.")
PY
  SECOND_COMPANY_ID="$(compose exec -T db psql -U postgres -d ai_odoo_runtime -At -c \
    "SELECT id FROM res_company WHERE name = 'AI Browser QA Company B'")"

  printf 'Starting disposable Odoo web service for browser acceptance...\n'
  compose up -d --wait odoo-web
  WEB_URL="http://$(compose port odoo-web 8069)"
  for attempt in $(seq 1 60); do
    if curl -fsS "$WEB_URL/web/login" >/dev/null; then
      break
    fi
    sleep 2
  done
  if ! curl -fsS "$WEB_URL/web/login" >/dev/null; then
    compose logs odoo-web
    printf 'Odoo web service did not become ready for browser acceptance.\n' >&2
    exit 1
  fi

  # Test-only dependency: neither the addon nor any container uses Playwright.
  # System packages are installed only in CI; locally, install them once yourself
  # with "playwright install-deps chromium".
  BROWSER_PYTHON="${ODOO20_BROWSER_PYTHON:-}"
  if [[ -z "$BROWSER_PYTHON" ]]; then
    printf 'Installing Playwright and Chromium for real browser acceptance...\n'
    BROWSER_VENV="$(mktemp -d)"
    python3 -m venv "$BROWSER_VENV"
    BROWSER_PYTHON="$BROWSER_VENV/bin/python"
    "$BROWSER_PYTHON" -m pip install --quiet -r "$ROOT/requirements-browser.txt"
    if [[ -n "${CI:-}" ]]; then
      "$BROWSER_PYTHON" -m playwright install --with-deps chromium
    else
      "$BROWSER_PYTHON" -m playwright install chromium
    fi
  fi

  printf 'Running desktop and mobile assistant checks as a non-admin user...\n'
  # Home, a list, a form and two reports.
  ODOO20_BROWSER_PATHS="${ODOO20_BROWSER_PATHS:-/web,/odoo/action-ai_odoo20.action_ai_odoo20_workspace,/odoo/action-ai_odoo20.action_ai_odoo20_workspace/new,/odoo/moves-analysis,/odoo/stock-report}" \
    ODOO20_BROWSER_SWITCH_COMPANY="$SECOND_COMPANY_ID" \
    ODOO20_BROWSER_URL="$WEB_URL" ODOO20_BROWSER_LOGIN="ai-browser-qa" ODOO20_BROWSER_PASSWORD="$BROWSER_PASSWORD" \
    "$BROWSER_PYTHON" "$ROOT/scripts/test_odoo20_browser.py"
  unset BROWSER_PASSWORD
  printf 'PASS: %s installed; framework, RAG, PostgreSQL RLS, and non-admin browser checks passed.\n' "$ODOO_ADDON"
fi
if [[ "$ODOO_ADDON" != "ai_odoo20" ]]; then
  printf 'PASS: %s installed and its enabled framework tests completed on Odoo %s.\n' "$ODOO_ADDON" "$ODOO_VERSION"
fi
