"""MCP tools for project-scoped knowledge; ERP record tools fail closed until delegated auth exists."""
import logging
import os
import uuid

import psycopg
from mcp.server.fastmcp import FastMCP
from knowledge import ingest_text as rag_ingest_text
from knowledge import search_knowledge as rag_search_knowledge

_logger = logging.getLogger(__name__)

mcp = FastMCP("AI ERP Knowledge MCP")

PGHOST = os.getenv("PGHOST", "db")
PGDATABASE = os.getenv("PGDATABASE", "odoo")
PGUSER = os.getenv("PGUSER", "odoo")
PGPASSWORD = os.getenv("PGPASSWORD", "")
PROJECT_KEY = os.getenv("PROJECT_KEY", "")
MCP_ACTOR_ID = os.getenv("MCP_ACTOR_ID", "mcp-service")
RAG_INGEST_ENABLED = os.getenv("RAG_INGEST_ENABLED", "false").lower() == "true"
RAG_SHARED_INGEST_APPROVED = os.getenv("RAG_SHARED_INGEST_APPROVED", "false").lower() == "true"


def database():
    if not PROJECT_KEY:
        raise RuntimeError("PROJECT_KEY must be configured; refusing unscoped access.")
    if not PGPASSWORD:
        raise RuntimeError("PGPASSWORD must be configured.")
    return psycopg.connect(host=PGHOST, dbname=PGDATABASE, user=PGUSER, password=PGPASSWORD)


def audit(conn, tool_name: str, decision: str, reason_code: str | None = None):
    """Persist minimal audit metadata; never store prompts, secrets or record payloads."""
    with conn.cursor() as cur:
        cur.execute("SELECT set_config('app.project_key', %s, true)", (PROJECT_KEY,))
        cur.execute(
            """INSERT INTO ai_tool_audit
               (project_key, company_id, actor_id, tool_name, decision, reason_code, request_id)
               VALUES (%s, NULL, %s, %s, %s, %s, %s)""",
            (PROJECT_KEY, MCP_ACTOR_ID, tool_name, decision, reason_code, str(uuid.uuid4())),
        )
    conn.commit()


def audit_failure(tool_name: str, decision: str, reason_code: str) -> None:
    """Audit a denial or error on its own connection.

    Best effort by design: the caller always raises afterwards, so an unavailable
    audit store can never turn a denial into an allow.
    """
    try:
        with database() as conn:
            audit(conn, tool_name, decision, reason_code)
    except Exception as exc:
        # The exception text can contain connection details; log its type only.
        _logger.error("Audit write failed: tool=%s decision=%s reason=%s error=%s",
                      tool_name, decision, reason_code, type(exc).__name__)


def deny(tool_name: str, reason_code: str, error: Exception):
    audit_failure(tool_name, "denied", reason_code)
    raise error


def fail(tool_name: str, exc: Exception):
    """Replace an infrastructure error with a safe one; hosts and logins stay in the server."""
    _logger.error("MCP tool failed: tool=%s error=%s", tool_name, type(exc).__name__)
    audit_failure(tool_name, "error", "retrieval_or_audit_error")
    raise RuntimeError("The knowledge service is unavailable.") from None


@mcp.tool()
def knowledge_search(query: str, limit: int = 5) -> list:
    """Search approved shared knowledge for this configured project. Not an ERP record reader."""
    if not query.strip() or len(query) > 4000:
        deny("knowledge_search", "invalid_input", ValueError("Query must contain 1-4000 characters."))
    if not 1 <= int(limit) <= 10:
        deny("knowledge_search", "invalid_input", ValueError("limit must be between 1 and 10."))
    try:
        with database() as conn:
            results = rag_search_knowledge(
                conn, project_key=PROJECT_KEY, query=query, company_id=None, limit=int(limit)
            )
            audit(conn, "knowledge_search", "allowed")
            return results
    except Exception as exc:
        fail("knowledge_search", exc)


@mcp.tool()
def knowledge_ingest(source: str, content: str) -> dict:
    """Ingest a small approved shared text/Markdown document; disabled unless explicitly enabled."""
    if not RAG_INGEST_ENABLED:
        deny("knowledge_ingest", "ingestion_disabled",
             PermissionError("Knowledge ingestion is disabled by server policy."))
    if not RAG_SHARED_INGEST_APPROVED:
        deny("knowledge_ingest", "shared_ingestion_not_approved",
             PermissionError("Shared knowledge ingestion requires explicit administrator approval."))
    if not source.strip() or len(source) > 250 or not content.strip() or len(content) > 50000:
        deny("knowledge_ingest", "invalid_input",
             ValueError("Source/content is empty or exceeds the configured size limit."))
    try:
        with database() as conn:
            # The document and its audit event are committed together or not at all.
            count = rag_ingest_text(
                conn, project_key=PROJECT_KEY, source=source, content=content,
                company_id=None, metadata={"ingested_by": MCP_ACTOR_ID},
                shared_approved=True, commit=False,
            )
            audit(conn, "knowledge_ingest", "allowed")
            return {"stored_chunks": count, "project_key": PROJECT_KEY, "source": source}
    except Exception as exc:
        fail("knowledge_ingest", exc)


@mcp.tool()
def odoo_read_records(model: str = "") -> dict:
    """Intentionally disabled: service-account access is not the active ERP user's access."""
    deny("odoo_read_records", "erp_tools_disabled", PermissionError(
        "ERP record tools are disabled until verified caller identity and delegated Odoo "
        "ACL/record-rule/company context are implemented."
    ))


@mcp.tool()
def pgvector_status() -> dict:
    """Check pgvector and the new knowledge/audit tables for the configured project."""
    try:
        with database() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT extversion FROM pg_extension WHERE extname='vector'")
                version = cur.fetchone()
                cur.execute("SELECT to_regclass('public.ai_knowledge_chunks'), to_regclass('public.ai_tool_audit')")
                knowledge_table, audit_table = cur.fetchone()
    except Exception as exc:
        fail("pgvector_status", exc)
    return {
        "database": PGDATABASE,
        "pgvector": version[0] if version else None,
        "knowledge_table": str(knowledge_table) if knowledge_table else None,
        "audit_table": str(audit_table) if audit_table else None,
        "project_key": PROJECT_KEY,
        "erp_record_tools": "disabled_pending_delegated_authorization",
    }


if __name__ == "__main__":
    mcp.run()
