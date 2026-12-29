# Retrieval-Augmented Generation

## Implemented foundation

The lightweight pipeline is in `ai-platform/mcp/knowledge.py`:
- UTF-8 Markdown/text ingestion, normalization and overlapping chunking;
- Ollama `/api/embed` embeddings (default `nomic-embed-text`, 768 dimensions);
- pgvector storage with source, SHA-256, chunk index, project/company metadata;
- project-scoped cosine retrieval, restricted to administrator-approved shared or matching-company
  chunks; maximum retrieval limit is bounded. Shared rows default to
  `shared_approved=false` and are excluded from retrieval until explicitly approved.

Apply `ai-platform/mcp/migrations/001_knowledge_and_audit.sql` and follow
`docs/ENGINEERING-IMPLEMENTATION-PLAYBOOK.md`.

## Current limits / production gates

Only .txt and .md files are supported. PDF/Office extraction, source ACL
synchronization, ingestion approval UI, malware scanning and retention remain
future work. The SQL migration provisions a dedicated NOLOGIN RAG table owner,
forces project/company RLS, gives the Odoo runtime login read-only knowledge
access, and keeps the MCP login separate from the table owner. MCP shared ingestion is disabled unless
`RAG_INGEST_ENABLED=true` and `RAG_SHARED_INGEST_APPROVED=true` are both set
by an administrator. MCP retrieval currently exposes
shared documents only until verified company/actor context is available.

Financial balances and transaction calculations must come from authoritative
ERP records under the active user's permissions, never semantic similarity.
