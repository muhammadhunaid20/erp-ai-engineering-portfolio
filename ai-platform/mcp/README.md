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
2. If MCP is enabled, create its dedicated login before applying the migration
   (or re-apply the migration after creating it):
   ```sql
   CREATE ROLE ai_rag_mcp LOGIN PASSWORD '<dedicated-secret>'
       NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
   ```
   Inject the password securely; never commit it.
3. Apply `ai-platform/mcp/migrations/001_knowledge_and_audit.sql` to the
   intended AI database as a PostgreSQL database administrator. The migration
   creates or hardens the `ai_rag_owner` NOLOGIN role and makes it the owner of
   both RAG tables. It hardens and grants the existing `ai_rag_mcp` role when
   present. The pgvector extension remains owned by the administrator.
4. Copy `ai-platform/mcp/.env.example` to a private local environment file
   (or inject the same variables through your process manager).
5. Configure `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`,
   `PROJECT_KEY`, `OLLAMA_URL`, and `MCP_ACTOR_ID`.
6. Keep `RAG_INGEST_ENABLED=false` except in a controlled ingestion workflow.
7. The migration grants the pre-created `ai_rag_mcp` login only the required
   knowledge/audit table and sequence permissions. Keep that role non-superuser,
   non-owner, `NOINHERIT`, and `NOBYPASSRLS`.
8. Configure the Odoo backend to connect as a separate non-superuser login
   (the disposable Odoo 20 harness uses `ai_odoo_app`). It receives
   `SELECT` only on `ai_knowledge_chunks`; it receives no access to
   `ai_tool_audit` and cannot ingest through this database path. Never use the
   PostgreSQL bootstrap/admin account as the Odoo web-service login.
9. Set `PGUSER=ai_rag_mcp` and its dedicated password in the private MCP
   environment. From this directory, create a virtual environment and install
   requirements: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`.
10. Run `python server.py` from this directory in the configured environment.

The default embedding model returns 768 dimensions; keep the model,
`EMBEDDING_DIMENSIONS`, and SQL `VECTOR(768)` schema aligned.

## Security boundaries

- Project key is server configuration, never a caller-supplied search argument.
- MCP search exposes shared knowledge only. Company-specific retrieval must
  wait for verified actor/company context.
- Odoo service-account reads are disabled; an allowlisted model is not a
  substitute for Odoo record rules.
- Audit events store actor, project, tool, decision and reason code, not prompt
  text, secrets or business-record payloads.
- `ai_rag_owner` is a NOLOGIN, non-superuser role that owns the RAG tables.
  The Odoo runtime login is a separate non-superuser with no
  `CREATEDB`, `CREATEROLE`, or `BYPASSRLS` privilege and has read-only
  access to knowledge chunks. The MCP login is also non-owner and has only
  the table privileges required for retrieval and controlled ingestion.
- The migration enables and forces RLS on both tables. The Odoo and MCP roles
  must not be superusers or table owners; otherwise PostgreSQL can bypass the
  policies. The RLS context is set by trusted application code and is defense
  in depth, not protection against compromise of the database credentials.
- The Odoo 20 CI runtime applies the migration as a database administrator and
  exercises company/project/shared-document and audit isolation using the
  separate non-owner MCP role. It also verifies Odoo's read-only table grants.
- Production still requires secret management, source ACL synchronization and
  delegated ERP identity.

## Container

Build from the repository root with
`docker build -t ai-erp-knowledge-mcp:dev ./ai-platform/mcp`.
The MCP server uses stdio transport and should run only in a trusted host.
