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
   intended AI database.
3. Copy `ai-platform/mcp/.env.example` to a private local environment file
   (or inject the same variables through your process manager).
4. Configure `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`,
   `PROJECT_KEY`, `OLLAMA_URL`, and `MCP_ACTOR_ID`.
5. Keep `RAG_INGEST_ENABLED=false` except in a controlled ingestion workflow.
6. From this directory, create a virtual environment and install the
   requirements: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`.
7. Run `python server.py` from this directory in the configured environment.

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
- Production still requires a non-owner database role, tested RLS policies,
  secret management, source ACL synchronization and delegated ERP identity.

## Container

Build from the repository root with
`docker build -t ai-erp-knowledge-mcp:dev ./ai-platform/mcp`.
The MCP server uses stdio transport and should run only in a trusted host.
