# AI ERP Knowledge MCP

Project-scoped knowledge retrieval tools backed by Ollama embeddings and
PostgreSQL pgvector. ERP record tools are intentionally disabled until the MCP
caller can be mapped to a verified Odoo user and delegated ACL/record-rule/
company context.

## Tools
- `knowledge_search`: semantic search over shared approved documents for the
  server-configured `PROJECT_KEY`; no ERP records are returned.
- `knowledge_ingest`: ingests bounded text/Markdown content only when
  `RAG_INGEST_ENABLED=true`.
- `pgvector_status`: checks pgvector and the knowledge/audit tables.
- `odoo_read_records`: intentionally fails closed pending delegated identity.

## Setup
1. Install the embedding model: `ollama pull nomic-embed-text`.
2. Apply `migrations/001_knowledge_and_audit.sql` to the dedicated AI database.
3. Configure `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`,
   `PROJECT_KEY`, `OLLAMA_URL`, and `MCP_ACTOR_ID`.
4. Keep `RAG_INGEST_ENABLED=false` except in a controlled ingestion workflow.
5. Run `pip install -r requirements.txt && python server.py`.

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

## Docker
`docker build -t ai-erp-knowledge-mcp:dev .`
The MCP server uses stdio transport and should run only in a trusted host.
