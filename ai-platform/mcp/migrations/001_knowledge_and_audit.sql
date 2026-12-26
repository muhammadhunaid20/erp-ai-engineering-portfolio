-- Apply once to the dedicated AI knowledge database.
-- Default dimensions match nomic-embed-text. Keep EMBEDDING_DIMENSIONS in sync.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS ai_knowledge_chunks (
    id BIGSERIAL PRIMARY KEY,
    project_key TEXT NOT NULL,
    company_id BIGINT NULL,
    shared_approved BOOLEAN NOT NULL DEFAULT FALSE,
    source TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(768) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    content_sha256 CHAR(64) NOT NULL,
    chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_key, source, company_id, content_sha256, chunk_index)
);
ALTER TABLE ai_knowledge_chunks
    ADD COLUMN IF NOT EXISTS shared_approved BOOLEAN NOT NULL DEFAULT FALSE;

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
ALTER TABLE ai_knowledge_chunks FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_knowledge_project_company_policy ON ai_knowledge_chunks;
CREATE POLICY ai_knowledge_project_company_policy ON ai_knowledge_chunks
    USING (
        project_key = current_setting('app.project_key', true)
        AND (
            (company_id IS NULL AND shared_approved IS TRUE)
            OR company_id = NULLIF(current_setting('app.company_id', true), '')::BIGINT
        )
    )
    WITH CHECK (
        project_key = current_setting('app.project_key', true)
        AND (
            (company_id IS NULL AND shared_approved IS TRUE)
            OR company_id = NULLIF(current_setting('app.company_id', true), '')::BIGINT
        )
    );

ALTER TABLE ai_tool_audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_tool_audit FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_tool_audit_project_policy ON ai_tool_audit;
CREATE POLICY ai_tool_audit_project_policy ON ai_tool_audit
    USING (project_key = current_setting('app.project_key', true))
    WITH CHECK (project_key = current_setting('app.project_key', true));
