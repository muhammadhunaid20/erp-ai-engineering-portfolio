# Retrieval-Augmented Generation

## Implemented foundation

The lightweight pipeline is in `mcp-platform/knowledge.py`:
- UTF-8 Markdown/text ingestion, normalization and overlapping chunking;
- Ollama `/api/embed` embeddings (default `nomic-embed-text`, 768 dimensions);
- pgvector storage with source, SHA-256, chunk index, project/company metadata;
- project-scoped cosine retrieval, restricted to shared or matching-company
  chunks; maximum retrieval limit is bounded.

Apply `mcp-platform/migrations/001_knowledge_and_audit.sql` and follow
`docs/ENGINEERING-IMPLEMENTATION-PLAYBOOK.md`.

## Current limits / production gates

Only .txt and .md files are supported. PDF/Office extraction, source ACL
synchronization, ingestion approval UI, malware scanning, retention and
production RLS policies remain future work. MCP retrieval currently exposes
shared documents only until verified company/actor context is available.

Financial balances and transaction calculations must come from authoritative
ERP records under the active user's permissions, never semantic similarity.
