#!/usr/bin/env bash
# Run the live evaluation: disposable Odoo and PostgreSQL, synthetic fixtures, a
# non-admin evaluator, and the existing shared Ollama service (inference only).
# Prerequisite: ./deployment/start-ai-services.sh
# Usage: scripts/run_odoo20_evaluation.sh [report.json]
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPORT="${1:-$ROOT/odoo20-eval-report.json}"
# Always generated: cleanup removes this project's volumes, so it must not match another stack.
PROJECT="ai-odoo-runtime-eval-$$-$RANDOM"
export AI_EVAL_DISPOSABLE=yes
export ODOO20_EVAL_MODEL="${ODOO20_EVAL_MODEL:-qwen2.5:1.5b}"
ODOO20_EVAL_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
export ODOO20_EVAL_PASSWORD

compose() {
  docker compose --project-name "$PROJECT" \
    -f "$ROOT/deployment/tests/odoo-runtime.compose.yaml" \
    -f "$ROOT/deployment/tests/odoo-evaluation.compose.yaml" "$@"
}
trap 'compose down --volumes --remove-orphans --rmi local >/dev/null 2>&1 || true' EXIT
ODOO_ARGS=(
  --database=ai_odoo_runtime --db_host=ai-runtime-db --db_port=5432
  --db_user=odoo --db_password=odoo-runtime-test
  --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons
)

docker network inspect "${AI_SHARED_NETWORK:-ai_shared}" >/dev/null 2>&1 || {
  printf 'The shared AI network is missing. Run ./deployment/start-ai-services.sh first.\n' >&2
  exit 2
}
printf 'Preparing the disposable database and images...\n'
compose build --quiet mcp-test &
BUILD=$!
compose up -d --wait db
compose exec -T db psql -q -U postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE ai_odoo_runtime OWNER postgres;"
compose exec -T db psql -q -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -c \
  "GRANT CONNECT, TEMPORARY ON DATABASE ai_odoo_runtime TO odoo;
   GRANT CONNECT ON DATABASE ai_odoo_runtime TO ai_rag_mcp;
   GRANT USAGE, CREATE ON SCHEMA public TO odoo;"
compose exec -T db psql -q -U postgres -d ai_odoo_runtime -v ON_ERROR_STOP=1 -f /opt/ai-knowledge-migration.sql
compose run --rm --no-deps -T odoo-test odoo "${ODOO_ARGS[@]}" \
  --init=ai_odoo20,stock_account --stop-after-init --without-demo --max-cron-threads=0 --log-level=warn
wait "$BUILD"

printf 'Seeding synthetic fixtures...\n'
compose run --rm --no-deps -T -e AI_EVAL_DISPOSABLE -e ODOO20_EVAL_PASSWORD -e ODOO20_EVAL_MODEL \
  odoo-test odoo shell "${ODOO_ARGS[@]}" --log-level=warn \
  < "$ROOT/ai-platform/evaluations/fixtures/seed_odoo20.py"
EVAL_PRIVATE_COMPANY_ID="$(compose exec -T db psql -U postgres -d ai_odoo_runtime -At -c \
  "SELECT id FROM res_company WHERE name = 'Evaluation Private Company'")"
# odoo shell can exit successfully after an error in the piped script.
[[ "$EVAL_PRIVATE_COMPANY_ID" =~ ^[0-9]+$ ]] || { printf 'Fixture seeding failed.\n' >&2; exit 1; }
export EVAL_PRIVATE_COMPANY_ID
compose run --rm --no-deps -T mcp-test python /opt/seed_knowledge.py

compose up -d --wait odoo-web
URL="http://$(compose port odoo-web 8069)"
for _ in $(seq 60); do curl -fsS "$URL/web/login" >/dev/null 2>&1 && break; sleep 1; done

printf 'Running the evaluation with %s...\n' "$ODOO20_EVAL_MODEL"
EVAL_COMMIT="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || true)" \
ODOO20_EVAL_URL="$URL" ODOO20_EVAL_DB=ai_odoo_runtime ODOO20_EVAL_LOGIN=ai-evaluator \
ODOO20_EVAL_FIXTURES_READY=true ODOO20_EVAL_TIMEOUT=180 ODOO20_EVAL_INCLUDE_ANSWERS=true \
PYTHONPATH="$ROOT/ai-platform/evaluations" \
  python3 "$ROOT/ai-platform/evaluations/run.py" --adapter adapters.odoo20 --output "$REPORT"
