"""Milestone 1 must never execute Odoo 19 or other ERP adapters."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "scripts" / "test_odoo_runtime.sh"


def test_runtime_harness_rejects_odoo19_before_docker():
    env = os.environ.copy()
    env.update({"ODOO_VERSION": "19.0", "ODOO_ADDON": "ai_odoo19"})
    result = subprocess.run(
        ["bash", str(HARNESS)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert "restricted to AI Odoo 20" in result.stderr


def test_runtime_harness_rejects_mismatched_adapter_before_docker():
    env = os.environ.copy()
    env.update({"ODOO_VERSION": "20.0", "ODOO_ADDON": "ai_odoo19"})
    result = subprocess.run(
        ["bash", str(HARNESS)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert "restricted to AI Odoo 20" in result.stderr



def test_odoo20_harness_uses_a_dedicated_least_privilege_runtime_role():
    compose = (ROOT / "deployment" / "compose.yaml").read_text(encoding="utf-8")
    provision = (ROOT / "deployment" / "provision-odoo-runtime-role.sh").read_text(encoding="utf-8")
    env_example = (ROOT / "deployment" / ".env.example").read_text(encoding="utf-8")

    assert "POSTGRES_USER: odoo" in compose  # bootstrap account remains DB-admin only
    assert "USER: ${ODOO_DB_USER:?Run deployment/provision-odoo-runtime-role.sh first}" in compose
    assert "PASSWORD: ${ODOO_DB_PASSWORD:?Run deployment/provision-odoo-runtime-role.sh first}" in compose
    assert "ODOO_DB_USER=ai_odoo_app" in env_example
    assert "CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS" in provision
    assert "ALTER ROLE ai_odoo_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS" in provision
    assert "ALTER TABLE %I.%I OWNER TO ai_odoo_app" in provision
    assert "ALTER ROLE ai_rag_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS" in provision
    assert "ALTER ROLE ai_rag_mcp LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS" in provision
    assert "DO $preflight$" in provision
    assert "mcp_role_valid" in provision
    assert "RAG owner/MCP role/RLS preflight failed; Odoo was not stopped or changed" in provision
    assert "DO $ownership$" in provision
    assert "END $ownership$;" in provision
    assert "Do not transfer ownership of the" in provision
    assert "REASSIGN OWNED BY odoo" not in provision
    assert "GRANT CONNECT, TEMPORARY ON DATABASE odoo20_ai_test TO ai_odoo_app" in provision
    assert "GRANT USAGE, CREATE ON SCHEMA public TO ai_odoo_app" in provision
    assert "has_database_privilege('ai_odoo_app', 'odoo20_ai_test', 'CREATE')" in provision
    assert "ALTER DATABASE odoo20_ai_test OWNER TO ai_odoo_app" not in provision
    assert "GRANT SELECT ON TABLE ai_knowledge_chunks TO ai_odoo_app" in provision
    assert "Both RAG tables must remain owned by ai_rag_owner" in provision
    assert "has_table_privilege('ai_odoo_app', 'ai_knowledge_chunks', 'SELECT')" in provision
    assert "ai_odoo_app must have read-only knowledge access" in provision
    assert "pg_dump -U odoo" in provision
    assert "docker compose down" not in provision



def test_odoo20_runtime_harness_runs_non_admin_browser_acceptance():
    runtime = (ROOT / "scripts" / "test_odoo_runtime.sh").read_text(encoding="utf-8")
    browser = (ROOT / "scripts" / "test_odoo20_browser.py").read_text(encoding="utf-8")
    compose = (ROOT / "deployment" / "tests" / "odoo-runtime.compose.yaml").read_text(encoding="utf-8")

    assert "ai-browser-qa" in runtime
    assert "BROWSER_PASSWORD" in runtime
    assert "test_odoo20_browser.py" in runtime
    assert "not user.has_group(\"base.group_system\")" in runtime
    assert "BROWSER_PASSWORD: ${BROWSER_PASSWORD:-}" in compose
    assert "page.set_viewport_size({\"width\": 375, \"height\": 812})" in browser
