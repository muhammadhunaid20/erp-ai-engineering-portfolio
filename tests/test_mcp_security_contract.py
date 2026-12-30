import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MCPBoundaryTests(unittest.TestCase):
    def test_unscoped_odoo_reader_fails_closed(self):
        source = (ROOT / "ai-platform/mcp/server.py").read_text()
        tree = ast.parse(source)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "odoo_read_records")
        self.assertIn("PermissionError", ast.unparse(function))
        self.assertIn("delegated", ast.unparse(function))

    def test_knowledge_search_is_project_and_company_scoped(self):
        source = (ROOT / "ai-platform/mcp/knowledge.py").read_text()
        self.assertIn("WHERE project_key=%s", source)
        self.assertIn("company_id IS NULL AND shared_approved IS TRUE", source)
        self.assertIn("company_id = %s AND %s::bigint IS NOT NULL", source)
        self.assertIn("limit must be an integer between 1 and 20", source)

    def test_audit_schema_and_smoke_dataset_exist(self):
        migration = (ROOT / "ai-platform/mcp/migrations/001_knowledge_and_audit.sql").read_text()
        dataset = ROOT / "ai-platform/evaluations/datasets/erp_ai_smoke.jsonl"
        self.assertIn("CREATE TABLE IF NOT EXISTS ai_tool_audit", migration)
        self.assertIn("CREATE ROLE ai_rag_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS", migration)
        self.assertIn("GRANT USAGE, CREATE ON SCHEMA public TO ai_rag_owner", migration)
        self.assertIn("DO $mcp_role$", migration)
        self.assertIn("SET ROLE ai_rag_owner", migration)
        self.assertIn("ALTER ROLE ai_rag_mcp LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS", migration)
        self.assertIn("RESET ROLE", migration)
        self.assertIn("GRANT SELECT ON ai_knowledge_chunks TO ai_odoo_app", migration)
        self.assertIn("ENABLE ROW LEVEL SECURITY", migration)
        self.assertIn("FORCE ROW LEVEL SECURITY", migration)
        self.assertIn("shared_approved BOOLEAN NOT NULL DEFAULT FALSE", migration)
        self.assertIn("current_setting('app.project_key', true)", migration)
        server = (ROOT / "ai-platform/mcp/server.py").read_text()
        self.assertIn("RAG_SHARED_INGEST_APPROVED", server)
        self.assertIn("Shared knowledge ingestion requires explicit administrator approval", server)
        self.assertTrue(dataset.exists())
        self.assertGreaterEqual(len(dataset.read_text().splitlines()), 5)
        rls_test = (ROOT / "deployment/tests/verify_rag_rls.sql").read_text()
        self.assertIn("Both RAG tables must be owned by the dedicated ai_rag_owner role", rls_test)
        self.assertIn("Odoo role must be non-privileged and read-only", rls_test)
        self.assertIn("has_database_privilege('odoo', current_database(), 'CREATE')", rls_test)


if __name__ == "__main__":
    unittest.main()
