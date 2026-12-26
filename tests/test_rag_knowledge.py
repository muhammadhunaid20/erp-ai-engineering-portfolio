import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

MODULE_PATH = Path(__file__).parents[1] / "ai-platform" / "mcp" / "knowledge.py"
SPEC = importlib.util.spec_from_file_location("rag_knowledge", MODULE_PATH)
rag = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = rag
SPEC.loader.exec_module(rag)


class ChunkingTests(unittest.TestCase):
    def test_empty_and_whitespace_return_no_chunks(self):
        self.assertEqual(rag.chunk_text("  \n "), [])

    def test_chunks_respect_size_and_overlap(self):
        chunks = rag.chunk_text(" ".join(f"word{i}" for i in range(80)), size=60, overlap=10)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 60 for chunk in chunks))
        self.assertIn(chunks[0].split()[-1], chunks[1].split())

    def test_invalid_overlap_rejected(self):
        with self.assertRaises(ValueError):
            rag.chunk_text("hello", size=10, overlap=10)

    def test_unsupported_file_rejected(self):
        with self.assertRaisesRegex(ValueError, "Only UTF-8"):
            rag.ingest_file(None, project_key="p1", path="secret.pdf")

    def test_project_scope_and_company_filter_are_in_query(self):
        class Cursor:
            description = []
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, query, params):
                self.query, self.params = query, params
            def fetchall(self): return []
        class Connection:
            def cursor(self):
                self.last = Cursor()
                return self.last
        conn = Connection()
        with patch.object(rag, "embed_texts", return_value=[[0.0] * rag.EMBEDDING_DIMENSIONS]):
            rag.search_knowledge(conn, project_key="project-a", company_id=7, query="policy")
        sql = conn.last.query
        self.assertIn("project_key=%s", sql)
        self.assertIn("(company_id IS NULL AND shared_approved IS TRUE) OR company_id IS NOT DISTINCT FROM %s", sql)
        self.assertEqual(conn.last.params[1:3], ("project-a", 7))


if __name__ == "__main__":
    unittest.main()
