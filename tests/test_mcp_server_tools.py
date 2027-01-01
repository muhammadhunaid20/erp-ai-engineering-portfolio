"""Call the shared MCP tools themselves, with the database and MCP SDK replaced by fakes."""
import importlib.util
import sys
import types
from pathlib import Path
from unittest.mock import patch

import pytest

MCP_ROOT = Path(__file__).resolve().parents[1] / "ai-platform" / "mcp"


class FakeDatabase:
    """Records executed SQL per transaction; only committed statements count."""

    def __init__(self):
        self.committed = []
        self.connections = 0
        self.fail_audit = False
        self.fail_connect = False

    def connect(self, **kwargs):
        if self.fail_connect:
            raise OSError("could not connect to host db.internal user ai_rag_mcp")
        self.connections += 1
        return FakeConnection(self)

    @property
    def audits(self):
        return [
            dict(zip(("project", "actor", "tool", "decision", "reason", "request"), params))
            for query, params in self.committed if "INSERT INTO ai_tool_audit" in query
        ]

    @property
    def stored_chunks(self):
        return [params for query, params in self.committed if "INSERT INTO ai_knowledge_chunks" in query]


class FakeConnection:
    def __init__(self, database):
        self.database, self.pending = database, []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *args):
        if exc_type is None:
            self.commit()
        return False

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.database.committed.extend(self.pending)
        self.pending = []


class FakeCursor:
    description = []

    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=()):
        if "ai_tool_audit" in query and self.connection.database.fail_audit:
            raise OSError("audit table unavailable")
        self.connection.pending.append((query, params))

    def fetchall(self):
        return []


@pytest.fixture
def load(monkeypatch):
    """Return a loader for server.py with the given environment, and its fake database."""
    database = FakeDatabase()

    class FastMCP:
        def __init__(self, name):
            self.name = name

        def tool(self):
            return lambda function: function

    for name in ("mcp", "mcp.server"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    fastmcp = types.ModuleType("mcp.server.fastmcp")
    fastmcp.FastMCP = FastMCP
    monkeypatch.setitem(sys.modules, "mcp.server.fastmcp", fastmcp)
    psycopg = types.ModuleType("psycopg")
    psycopg.connect = database.connect
    monkeypatch.setitem(sys.modules, "psycopg", psycopg)
    monkeypatch.delitem(sys.modules, "knowledge", raising=False)
    monkeypatch.syspath_prepend(str(MCP_ROOT))

    def loader(**environment):
        for key in ("RAG_INGEST_ENABLED", "RAG_SHARED_INGEST_APPROVED"):
            monkeypatch.delenv(key, raising=False)
        for key, value in {"PROJECT_KEY": "project_a", "PGPASSWORD": "synthetic", **environment}.items():
            monkeypatch.setenv(key, value)
        spec = importlib.util.spec_from_file_location("mcp_server_under_test", MCP_ROOT / "server.py")
        server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server)
        dimensions = sys.modules["knowledge"].EMBEDDING_DIMENSIONS
        monkeypatch.setattr(sys.modules["knowledge"], "embed_texts",
                            lambda texts: [[0.1] * dimensions for _ in texts])
        return server

    return loader, database


APPROVED = {"RAG_INGEST_ENABLED": "true", "RAG_SHARED_INGEST_APPROVED": "true"}


def test_search_is_scoped_to_the_configured_project_and_audited(load):
    loader, database = load
    assert loader().knowledge_search("approved policy", 3) == []
    scope = next(params for query, params in database.committed if "app.company_id" in query)
    assert scope == ("project_a", "")
    search = next(params for query, params in database.committed if "FROM ai_knowledge_chunks" in query)
    assert search[1] == "project_a" and search[2] is None and search[-1] == 3
    assert [(a["tool"], a["decision"]) for a in database.audits] == [("knowledge_search", "allowed")]


@pytest.mark.parametrize("query,limit", [("", 5), ("   ", 5), ("x" * 4001, 5), ("policy", 0), ("policy", 11)])
def test_out_of_bounds_search_is_denied_and_audited(load, query, limit):
    loader, database = load
    with pytest.raises(ValueError):
        loader().knowledge_search(query, limit)
    assert not any("FROM ai_knowledge_chunks" in sql for sql, _ in database.committed)
    assert [(a["decision"], a["reason"]) for a in database.audits] == [("denied", "invalid_input")]


@pytest.mark.parametrize("environment,reason", [
    ({}, "ingestion_disabled"),
    ({"RAG_INGEST_ENABLED": "true"}, "shared_ingestion_not_approved"),
    ({"RAG_SHARED_INGEST_APPROVED": "true"}, "ingestion_disabled"),
])
def test_ingestion_needs_both_approvals_and_denials_are_audited(load, environment, reason):
    loader, database = load
    with pytest.raises(PermissionError):
        loader(**environment).knowledge_ingest("policy.md", "content")
    assert not database.stored_chunks
    assert [(a["tool"], a["decision"], a["reason"]) for a in database.audits] == [
        ("knowledge_ingest", "denied", reason)]


@pytest.mark.parametrize("source,content", [("", "x"), ("s" * 251, "x"), ("s.md", " "), ("s.md", "x" * 50001)])
def test_out_of_bounds_ingestion_is_denied_and_audited(load, source, content):
    loader, database = load
    with pytest.raises(ValueError):
        loader(**APPROVED).knowledge_ingest(source, content)
    assert not database.stored_chunks
    assert [(a["decision"], a["reason"]) for a in database.audits] == [("denied", "invalid_input")]


def test_approved_ingestion_stores_only_shared_project_chunks(load):
    loader, database = load
    result = loader(**APPROVED).knowledge_ingest("policy.md", "Approved content")
    assert result == {"stored_chunks": 1, "project_key": "project_a", "source": "policy.md"}
    assert database.stored_chunks[0][:4] == ("project_a", None, True, "policy.md")
    assert [a["decision"] for a in database.audits] == ["allowed"]


def test_ingestion_is_rolled_back_when_it_cannot_be_audited(load):
    loader, database = load
    server = loader(**APPROVED)
    database.fail_audit = True
    with pytest.raises(RuntimeError):
        server.knowledge_ingest("policy.md", "Approved content")
    assert not database.stored_chunks


def test_erp_record_tool_is_disabled_and_the_attempt_is_audited(load):
    loader, database = load
    with pytest.raises(PermissionError, match="disabled"):
        loader().odoo_read_records()
    assert [(a["tool"], a["decision"], a["reason"]) for a in database.audits] == [
        ("odoo_read_records", "denied", "erp_tools_disabled")]


@pytest.mark.parametrize("failure", ["fail_audit", "fail_connect"])
def test_a_failed_audit_never_turns_a_denial_into_an_allow(load, failure):
    loader, database = load
    server = loader()
    setattr(database, failure, True)
    with pytest.raises(PermissionError):
        server.odoo_read_records()
    with pytest.raises(PermissionError):
        server.knowledge_ingest("policy.md", "content")
    with pytest.raises(ValueError):
        server.knowledge_search("", 5)


def test_missing_project_scope_refuses_every_data_tool(load):
    loader, database = load
    server = loader(PROJECT_KEY="", **APPROVED)
    for call in (lambda: server.knowledge_search("policy"), lambda: server.knowledge_ingest("a.md", "b"),
                 server.pgvector_status):
        with pytest.raises(RuntimeError):
            call()
    assert database.connections == 0


def test_infrastructure_errors_are_safe_and_audited_when_possible(load):
    loader, database = load
    server = loader()
    with patch.object(sys.modules["knowledge"], "embed_texts",
                      side_effect=RuntimeError("http://ollama.internal refused")):
        with pytest.raises(RuntimeError) as failure:
            server.knowledge_search("private question")
    assert "ollama" not in str(failure.value)
    assert [(a["decision"], a["reason"]) for a in database.audits] == [("error", "retrieval_or_audit_error")]
    database.fail_connect = True
    for call in (lambda: server.knowledge_search("policy"), server.pgvector_status):
        with pytest.raises(RuntimeError) as failure:
            call()
        assert "db.internal" not in str(failure.value) and "ai_rag_mcp" not in str(failure.value)


def test_audit_events_never_contain_queries_or_documents(load):
    loader, database = load
    server = loader(**APPROVED)
    server.knowledge_search("PRIVATE_QUERY_TEXT")
    server.knowledge_ingest("policy.md", "PRIVATE_DOCUMENT_TEXT")
    with pytest.raises(ValueError):
        server.knowledge_search("PRIVATE_QUERY_TEXT" * 1000)
    assert len(database.audits) == 3
    assert "PRIVATE" not in repr(database.audits)
