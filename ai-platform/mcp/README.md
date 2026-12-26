# AI ERP Knowledge MCP

Project-scoped knowledge retrieval tools backed by Ollama embeddings and
PostgreSQL pgvector. ERP record tools intentionally remain disabled until the
MCP caller can be mapped to a verified Odoo user and delegated ACL/record-rule/
company context.

## Tools

- `knowledge_search`: semantic search over shared approved documents for the
  server-configured `PROJECT_KEY`; no ERP records are returned.
- `knowledge_ingest`: ingests bounded text/Markdown content only when
  `RAG_INGEST_ENABLED=true`.
- `pgvector_status`: checks pgvector and the knowledge/audit tables.
- `odoo_read_records`: intentionally fails closed pending delegated identity.

## Setup

1. Install the embedding model in the shared Ollama service:
   `docker exec ollama ollama pull nomic-embed-text`.
2. Apply `ai-platform/mcp/migrations/001_knowledge_and_audit.sql` to the
   intended AI database as a database administrator/owner, not as an application
   login. Keep the knowledge tables owned by that administrator role.
3. Copy `ai-platform/mcp/.env.example` to a private local environment file
   (or inject the same variables through your process manager).
4. Configure `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`,
   `PROJECT_KEY`, `OLLAMA_URL`, and `MCP_ACTOR_ID`.
5. Keep `RAG_INGEST_ENABLED=false` except in a controlled ingestion workflow.
6. Create a dedicated non-owner MCP login with a strong secret; do not use a
   PostgreSQL superuser, `BYPASSRLS` role, or table owner. Grant `SELECT, INSERT,
   DELETE` on `ai_knowledge_chunks`, `SELECT, INSERT` on `ai_tool_audit`, and
   `USAGE` on their sequences to this role. Grant the Odoo database login
   `SELECT` only on `ai_knowledge_chunks`.
7. Set `PGUSER=ai_rag_mcp` and its dedicated password in the private MCP
   environment. From this directory, create a virtual environment and install
   requirements: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`.
8. Run `python server.py` from this directory in the configured environment.

The default embedding model returns 768 dimensions; keep the model,
`EMBEDDING_DIMENSIONS`, and SQL `VECTOR(768)` schema aligned.

### Example least-privilege grants

Run the following once as a database administrator after applying the migration.
Replace the database name, Odoo login, and password placeholder with the actual
deployment values; inject the password securely rather than committing it.

```sql
CREATE ROLE ai_rag_mcp
    LOGIN PASSWORD '<dedicated-secret>'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

GRANT CONNECT ON DATABASE project_a_odoo20 TO ai_rag_mcp;
GRANT USAGE ON SCHEMA public TO ai_rag_mcp;
GRANT SELECT, INSERT, DELETE ON ai_knowledge_chunks TO ai_rag_mcp;
GRANT USAGE, SELECT ON SEQUENCE ai_knowledge_chunks_id_seq TO ai_rag_mcp;
GRANT SELECT, INSERT ON ai_tool_audit TO ai_rag_mcp;
GRANT USAGE, SELECT ON SEQUENCE ai_tool_audit_id_seq TO ai_rag_mcp;

-- Odoo retrieves knowledge but does not ingest it through this database path.
GRANT SELECT ON ai_knowledge_chunks TO odoo;
ALTER ROLE odoo NOSUPERUSER NOBYPASSRLS;
```

The migration must be applied by a separate database administrator so the
knowledge tables are not owned by either application login. Confirm the Odoo
login also has no `BYPASSRLS` and is not the owner of these tables.

## Security boundaries

- Project key is server configuration, never a caller-supplied search argument.
- MCP search exposes shared knowledge only. Company-specific retrieval must
  wait for verified actor/company context.
- Odoo service-account reads are disabled; an allowlisted model is not a
  substitute for Odoo record rules.
- Audit events store actor, project, tool, decision and reason code, not prompt
  text, secrets or business-record payloads.
- The Odoo database login must be non-superuser, have no `BYPASSRLS`, and must
  not own the knowledge tables. It receives read-only access to knowledge chunks.
  MCP uses its own non-owner login with only the table privileges required for
  retrieval and controlled ingestion.
- The migration enables and forces RLS. The Odoo and MCP roles must not be
  superusers or table owners; otherwise PostgreSQL can bypass the policies. The
  RLS context is set by trusted application code and is defense in depth, not
  protection against compromise of the database credentials themselves.
- The Odoo 20 CI runtime applies the migration as a database administrator and
  exercises company/project/shared-document and audit isolation using the
  separate non-owner MCP role. It also verifies Odoo's read-only table grants.
- Production still requires secret management, source ACL synchronization and
  delegated ERP identity.

## Container

Build from the repository root with
`docker build -t ai-erp-knowledge-mcp:dev ./ai-platform/mcp`.
The MCP server uses stdio transport and should run only in a trusted host.
