import http.client
import importlib.util
import json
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
    def test_embedding_response_must_be_an_object_with_finite_vectors(self):
        class Response:
            def __init__(self, payload): self.payload = payload
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1): return self.payload if size < 0 else self.payload[:size]

        cases = [
            b"[]",
            b"{",
            __import__("json").dumps({"embeddings": [[0.0] * (rag.EMBEDDING_DIMENSIONS - 1)]}).encode(),
            __import__("json").dumps({"embeddings": [[float("nan")] * rag.EMBEDDING_DIMENSIONS]}).encode(),
            __import__("json").dumps({"embeddings": [[True] * rag.EMBEDDING_DIMENSIONS]}).encode(),
        ]
        for payload in cases:
            with self.subTest(payload=payload[:20]), patch.object(
                rag, "urlopen", return_value=Response(payload)
            ), self.assertRaises(RuntimeError):
                rag.embed_texts(["policy"])

    def test_truncated_and_oversized_embedding_bodies_are_rejected(self):
        class Response:
            def __init__(self, body): self.body = body
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1):
                if isinstance(self.body, Exception):
                    raise self.body
                return self.body if size < 0 else self.body[:size]

        valid = json.dumps({"embeddings": [[0.1] * rag.EMBEDDING_DIMENSIONS]}).encode()
        for body in (http.client.IncompleteRead(b"{"), valid + b" " * rag.MAX_RESPONSE_BYTES,
                     b"[" * 100000):
            with self.subTest(body=repr(body)[:20]), patch.object(
                rag, "urlopen", return_value=Response(body)
            ), self.assertRaises(RuntimeError):
                rag.embed_texts(["policy"])

    def test_search_rejects_unbounded_or_invalid_inputs(self):
        class Connection:
            def cursor(self):
                raise AssertionError("Invalid input must be rejected before database access")
        conn = Connection()
        for kwargs in (
            {"project_key": "", "query": "policy"},
            {"project_key": "p1", "query": " "},
            {"project_key": "p1", "query": "x" * 4001},
            {"project_key": "p1", "query": "policy", "limit": True},
            {"project_key": "p1", "query": "policy", "company_id": 0},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                rag.search_knowledge(conn, **kwargs)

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

    def test_chunk_text_keeps_list_items_on_their_own_lines(self):
        self.assertEqual(rag.chunk_text("# Returns\r\n\n-  Within 14 days \n- Not opened"),
                         ["# Returns\n- Within 14 days\n- Not opened"])

    def test_unsupported_file_rejected(self):
        with self.assertRaisesRegex(ValueError, "Only UTF-8"):
            rag.ingest_file(None, project_key="p1", path="secret.pdf")


    def test_shared_ingestion_persists_explicit_approval_flag(self):
        class Cursor:
            def __init__(self): self.calls = []
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, query, params): self.calls.append((query, params))
        class Connection:
            def __init__(self): self.last = Cursor(); self.committed = False
            def cursor(self): return self.last
            def commit(self): self.committed = True
        conn = Connection()
        with patch.object(rag, "embed_texts", return_value=[[0.0] * rag.EMBEDDING_DIMENSIONS]):
            rag.ingest_text(conn, project_key="p1", source="policy.md",
                            content="Approved policy", shared_approved=True)
        insert_sql, insert_params = conn.last.calls[-1]
        self.assertIn("shared_approved", insert_sql)
        self.assertIs(insert_params[2], True)
        self.assertTrue(conn.committed)

    def test_company_private_ingestion_cannot_be_marked_shared(self):
        class Cursor:
            def __init__(self): self.calls = []
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, query, params): self.calls.append((query, params))
        class Connection:
            def __init__(self): self.last = Cursor()
            def cursor(self): return self.last
            def commit(self): pass
        conn = Connection()
        with patch.object(rag, "embed_texts", return_value=[[0.0] * rag.EMBEDDING_DIMENSIONS]):
            rag.ingest_text(conn, project_key="p1", source="internal.md",
                            content="Private policy", company_id=7, shared_approved=True)
        self.assertIs(conn.last.calls[-1][1][2], False)


    def test_unscoped_search_can_only_return_approved_shared_chunks(self):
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
            rag.search_knowledge(conn, project_key="project-a", query="policy", company_id=None)
        self.assertIn("company_id IS NULL AND shared_approved IS TRUE", conn.last.query)
        self.assertIn("company_id = %s AND %s::bigint IS NOT NULL", conn.last.query)
        self.assertEqual(conn.last.params[1:4], ("project-a", None, None))

    def test_search_returns_stable_source_chunk_and_relevance_metadata(self):
        from types import SimpleNamespace

        class Cursor:
            description = [
                SimpleNamespace(name=name)
                for name in ("id", "source", "chunk_index", "content", "company_id", "metadata", "similarity")
            ]
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, query, params): self.query, self.params = query, params
            def fetchall(self):
                return [(42, "policy.md", 3, "approved policy", None, {"kind": "policy"}, 0.91)]

        class Connection:
            def cursor(self):
                self.last = Cursor()
                return self.last

        conn = Connection()
        with patch.object(rag, "embed_texts", return_value=[[0.0] * rag.EMBEDDING_DIMENSIONS]):
            results = rag.search_knowledge(conn, project_key="project-a", query="policy")
        self.assertEqual(results, [{
            "id": 42,
            "source": "policy.md",
            "chunk_index": 3,
            "content": "approved policy",
            "company_id": None,
            "metadata": {"kind": "policy"},
            "similarity": 0.91,
        }])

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
        self.assertIn("SELECT id, source, chunk_index, content", sql)
        self.assertIn("(company_id IS NULL AND shared_approved IS TRUE) OR (company_id = %s AND %s::bigint IS NOT NULL)", sql)
        self.assertEqual(conn.last.params[1:4], ("project-a", 7, 7))


if __name__ == "__main__":
    unittest.main()
