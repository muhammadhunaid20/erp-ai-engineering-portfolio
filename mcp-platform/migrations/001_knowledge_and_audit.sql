-- Apply once to the dedicated AI knowledge database.
-- Default dimensions match nomic-embed-text. Keep EMBEDDING_DIMENSIONS in sync.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS ai_knowledge_chunks (
    id BIGSERIAL PRIMARY KEY,
    project_key TEXT NOT NULL,
    company_id BIGINT NULL,
    source TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(768) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    content_sha256 CHAR(64) NOT NULL,
    chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_key, source, company_id, content_sha256, chunk_index)
);
CREATE INDEX IF NOT EXISTS ai_knowledge_project_company_idx
    ON ai_knowledge_chunks(project_key, company_id);
CREATE INDEX IF NOT EXISTS ai_knowledge_embedding_hnsw_idx
    ON ai_knowledge_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS ai_tool_audit (
    id BIGSERIAL PRIMARY KEY,
    project_key TEXT NOT NULL,
    company_id BIGINT NULL,
    actor_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('allowed','denied','error')),
    reason_code TEXT NULL,
    request_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ai_tool_audit_scope_time_idx
    ON ai_tool_audit(project_key, company_id, created_at DESC);

-- Isolation is enforced in every retrieval query, not only by RLS.
-- Production deployments must use a non-owner DB role and enable RLS as an
-- additional defence; never grant the application role BYPASSRLS.
ALTER TABLE ai_knowledge_chunks ENABLE ROW LEVEL SECURITY;
