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
compose() {
  ODOO_VERSION="$ODOO_VERSION" ODOO_ADDON="$ODOO_ADDON" \
    docker compose --project-name "$PROJECT" -f "$COMPOSE_FILE" "$@"
}
cleanup() {
  compose down --volumes --remove-orphans >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

odoo_command() {
  compose run --rm --no-deps odoo-test odoo \
    --database=ai_odoo_runtime \
    --db_host=db \
    --db_port=5432 \
    --db_user=odoo \
    --db_password=odoo-runtime-test \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    "$@" \
    --stop-after-init \
    --without-demo=1 \
    --max-cron-threads=0 \
    --workers=0 \
    --log-level=test
}

printf 'Validating disposable Odoo %s runtime harness for %s...\n' "$ODOO_VERSION" "$ODOO_ADDON"
compose config -q
compose up -d --wait db
printf 'Installing addon and running framework tests (first run downloads the Odoo image)...\n'
odoo_command --init="$ODOO_ADDON" --test-enable --test-tags="/$ODOO_ADDON"

if [[ "$ODOO_VERSION" == "20.0" ]]; then
  printf 'Simulating an existing 20.0.1.8.0 installation and verifying the forward migration...\n'
  compose exec -T db psql -v ON_ERROR_STOP=1 -U odoo -d ai_odoo_runtime \
    -c "DROP TABLE IF EXISTS ai_knowledge_chunks CASCADE; UPDATE ir_module_module SET latest_version='20.0.1.8.0' WHERE name='ai_odoo20';"
  odoo_command --update=ai_odoo20

  schema_state="$(compose exec -T db psql -U odoo -d ai_odoo_runtime -Atc "
    SELECT
      (to_regclass('public.ai_knowledge_chunks') IS NOT NULL)::text || '|' ||
      EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='ai_knowledge_embedding_hnsw_idx')::text || '|' ||
      EXISTS (SELECT 1 FROM pg_policies WHERE tablename='ai_knowledge_chunks' AND policyname='ai_knowledge_project_company_policy')::text || '|' ||
      (SELECT (relrowsecurity AND relforcerowsecurity)::text
       FROM pg_class WHERE oid='public.ai_knowledge_chunks'::regclass);
  ")"
  if [[ "$schema_state" != "true|true|true|true" ]]; then
    printf 'FAIL: Odoo 20 RAG forward migration schema verification returned: %s\n' "$schema_state" >&2
    exit 1
  fi
  printf 'PASS: Odoo 20 forward migration recreated the table, HNSW index, company policy and forced RLS.\n'
fi

printf 'PASS: %s installed and its enabled framework tests completed on Odoo %s.\n' "$ODOO_ADDON" "$ODOO_VERSION"
