"""Call the real MCP tools through the MCP SDK, as the restricted role, in a disposable database.

Only the embedding request is replaced, so the harness needs no model server.
"""
import asyncio
import os
import sys

import psycopg

sys.path.insert(0, "/app")
os.environ.update(RAG_INGEST_ENABLED="true", RAG_SHARED_INGEST_APPROVED="true")

import knowledge  # noqa: E402
import server  # noqa: E402

if not server.PGDATABASE.startswith("ai_odoo_runtime"):
    raise SystemExit("Refusing to run: this check writes to a disposable ai_odoo_runtime database only.")

knowledge.embed_texts = lambda texts: [[1.0] + [0.0] * (knowledge.EMBEDDING_DIMENSIONS - 1) for _ in texts]


def call(name, **arguments):
    """Return the tool result, or the error text a client would receive."""
    try:
        result = asyncio.run(server.mcp.call_tool(name, arguments))
    except Exception as exc:
        return None, str(exc)
    return result, None


def rows(query, *params):
    with psycopg.connect(host=server.PGHOST, dbname=server.PGDATABASE, user=server.PGUSER,
                         password=server.PGPASSWORD) as conn, conn.cursor() as cur:
        cur.execute("SELECT set_config('app.project_key', %s, true)", (server.PROJECT_KEY,))
        cur.execute(query, params)
        return cur.fetchall()


def audits(tool):
    return rows("SELECT decision, reason_code FROM ai_tool_audit WHERE tool_name = %s ORDER BY id", tool)


def expect(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)


tools = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
expect(tools == {"knowledge_search", "knowledge_ingest", "odoo_read_records", "pgvector_status"},
       "unexpected tool list: %s" % sorted(tools))

result, error = call("knowledge_ingest", source="mcp-runtime-policy.md", content="Synthetic runtime policy.")
expect(error is None, "approved ingestion failed: %s" % error)

result, error = call("knowledge_search", query="synthetic policy", limit=10)
expect(error is None and "mcp-runtime-policy.md" in str(result), "search did not return the ingested document")
for private in ("foreign-project-policy.md", "foreign-company-policy.md", "company-private-policy.md"):
    expect(private not in str(result), "search returned %s from another scope" % private)

result, error = call("knowledge_search", query="synthetic policy", limit=11)
expect(error is not None, "an unbounded search was accepted")
for arguments in ({}, {"model": "res.partner"}):
    result, error = call("odoo_read_records", **arguments)
    expect(error is not None and "disabled" in error, "the ERP record tool did not refuse")

server.RAG_SHARED_INGEST_APPROVED = False
result, error = call("knowledge_ingest", source="unapproved.md", content="Synthetic")
expect(error is not None, "ingestion without shared approval was accepted")
expect(not rows("SELECT 1 FROM ai_knowledge_chunks WHERE source = 'unapproved.md'"), "a denied document was stored")

expect(audits("knowledge_search") == [("allowed", None), ("denied", "invalid_input")], "search audit is wrong")
expect(audits("knowledge_ingest") == [("allowed", None), ("denied", "shared_ingestion_not_approved")],
       "ingestion audit is wrong")
expect(audits("odoo_read_records") == [("denied", "erp_tools_disabled")] * 2, "ERP tool audit is wrong")

server.PROJECT_KEY = "project_without_documents"
result, error = call("knowledge_search", query="synthetic policy", limit=10)
expect(error is None and "policy.md" not in str(result), "another project can read project_a documents")
print("PASS: MCP tools enforce bounds, approval and project scope, and audit every decision.")
