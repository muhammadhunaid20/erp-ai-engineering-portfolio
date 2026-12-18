"""Read-only Odoo MCP tools and project-isolated pgvector RAG storage."""
import json
import os
import urllib.request

import psycopg
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ERP AI Engineering Lab")

ODOO_URL = os.getenv("ODOO_URL", "http://odoo-odoo-1:8069").rstrip("/")
ODOO_DB = os.getenv("ODOO_DB", "project_a_odoo20")
ODOO_USER = os.getenv("ODOO_USER", "")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "")
PGHOST = os.getenv("PGHOST", "odoo-db-1")
PGDATABASE = os.getenv("PGDATABASE", ODOO_DB)
PGUSER = os.getenv("PGUSER", "odoo")
PGPASSWORD = os.getenv("PGPASSWORD", "")
PROJECT_KEY = os.getenv("PROJECT_KEY", "project_a")

ALLOWED_MODELS = {
    "res.partner": ["id", "name", "email", "phone", "is_company"],
    "res.users": ["id", "name", "login", "active"],
    "res.company": ["id", "name"],
    "product.product": ["id", "name", "default_code", "active"],
    "stock.warehouse": ["id", "name", "code", "company_id"],
}

def odoo_call(service, method, args):
    payload = {
        "jsonrpc": "2.0", "method": "call", "id": 1,
        "params": {"service": service, "method": method, "args": args},
    }
    req = urllib.request.Request(
        ODOO_URL + "/jsonrpc",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        result = json.loads(response.read())
    if result.get("error"):
        raise RuntimeError("Odoo request failed; check connection and credentials.")
    return result.get("result")

def authenticate():
    if not ODOO_USER or not ODOO_PASSWORD:
        raise RuntimeError("Set ODOO_USER and ODOO_PASSWORD.")
    uid = odoo_call("common", "authenticate",
                    [ODOO_DB, ODOO_USER, ODOO_PASSWORD, {}])
    if not uid:
        raise RuntimeError("Odoo authentication failed.")
    return uid

@mcp.tool()
def odoo_read_records(model: str, limit: int = 20) -> dict:
    """Read a limited set of approved Odoo records. No writes are allowed."""
    if model not in ALLOWED_MODELS:
        raise ValueError("Model is not allowlisted.")
    uid = authenticate()
    rows = odoo_call(
        "object", "execute_kw",
        [ODOO_DB, uid, ODOO_PASSWORD, model, "search_read",
         [[]], {"fields": ALLOWED_MODELS[model],
                "limit": max(1, min(int(limit), 100))}],
    )
    return {"model": model, "count": len(rows), "records": rows}

@mcp.tool()
def pgvector_status() -> dict:
    """Check pgvector extension and project knowledge-table availability."""
    with psycopg.connect(
        host=PGHOST, dbname=PGDATABASE, user=PGUSER, password=PGPASSWORD
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT extversion FROM pg_extension WHERE extname='vector'")
            version = cur.fetchone()
            cur.execute("""
                SELECT to_regclass('public.ai_knowledge')
            """)
            table = cur.fetchone()[0]
    return {"database": PGDATABASE, "pgvector": version[0] if version else None,
            "knowledge_table": str(table) if table else None,
            "project_key": PROJECT_KEY}

@mcp.tool()
def search_knowledge(embedding: list[float], limit: int = 5) -> list:
    """Search only this project's stored knowledge using a 1536-dimension embedding."""
    if len(embedding) != 1536:
        raise ValueError("Embedding must contain exactly 1536 dimensions.")
    limit = max(1, min(int(limit), 20))
    vector = "[" + ",".join(str(float(x)) for x in embedding) + "]"
    with psycopg.connect(
        host=PGHOST, dbname=PGDATABASE, user=PGUSER, password=PGPASSWORD
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT source, content, metadata,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM ai_knowledge
                WHERE project_key = %s
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (vector, PROJECT_KEY, vector, limit))
            return [
                {"source": r[0], "content": r[1],
                 "metadata": r[2], "similarity": float(r[3])}
                for r in cur.fetchall()
            ]

@mcp.tool()
def store_knowledge(source: str, content: str,
                    embedding: list[float]) -> dict:
    """Store supplied text and its embedding in this project's isolated knowledge space."""
    if len(embedding) != 1536:
        raise ValueError("Embedding must contain exactly 1536 dimensions.")
    if not content.strip() or len(content) > 20000:
        raise ValueError("Content must be between 1 and 20000 characters.")
    vector = "[" + ",".join(str(float(x)) for x in embedding) + "]"
    with psycopg.connect(
        host=PGHOST, dbname=PGDATABASE, user=PGUSER, password=PGPASSWORD
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ai_knowledge(project_key, source, content, embedding)
                VALUES (%s, %s, %s, %s::vector) RETURNING id
            """, (PROJECT_KEY, source[:250], content, vector))
            row_id = cur.fetchone()[0]
    return {"stored": True, "id": row_id, "project_key": PROJECT_KEY}

if __name__ == "__main__":
    mcp.run()
