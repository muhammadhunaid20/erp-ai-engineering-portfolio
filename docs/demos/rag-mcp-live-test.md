# Live RAG + MCP Integration Test

Date: 2026-12-25

## Environment
- Existing Odoo 20 container and PostgreSQL database
- Existing Ollama instance
- Embedding model: nomic-embed-text
- Chat model available: qwen2.5:1.5b
- Vector storage: pgvector, 768 dimensions

## Verified results
- Knowledge document ingestion: PASS (1 chunk)
- Vector retrieval: PASS
- MCP stdio initialization: PASS
- MCP tool discovery: PASS (4 tools)
- MCP knowledge_search invocation: PASS
- Search result similarity: 0.7266
- Audit event: PASS (knowledge_search / allowed)

## Discovered MCP tools
- knowledge_search
- knowledge_ingest
- odoo_read_records
- pgvector_status

## Security limitation
odoo_read_records remains fail-closed. Active-user identity propagation
and Odoo ACL/record-rule enforcement have not yet been implemented
or verified. RLS production isolation with a non-owner database role
also remains to be tested.
