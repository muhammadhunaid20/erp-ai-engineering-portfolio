-- Apply as a PostgreSQL database administrator to the dedicated AI knowledge database.
-- pgvector remains owned by the bootstrap/database administrator. Application tables
-- are owned by a separate NOLOGIN role so neither Odoo nor MCP can bypass RLS.
CREATE EXTENSION IF NOT EXISTS vector;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_rag_owner') THEN
        EXECUTE 'CREATE ROLE ai_rag_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS';
    END IF;
END
$$;

ALTER ROLE ai_rag_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO ai_rag_owner;

DO $mcp_role$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_rag_mcp') THEN
        ALTER ROLE ai_rag_mcp LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$mcp_role$;

-- If this migration is re-applied to an older installation, move existing RAG
-- tables and their serial sequences to the dedicated owner before using SET ROLE.
DO $$
BEGIN
    IF to_regclass('public.ai_knowledge_chunks') IS NOT NULL THEN
        ALTER TABLE public.ai_knowledge_chunks OWNER TO ai_rag_owner;
    END IF;
    IF to_regclass('public.ai_tool_audit') IS NOT NULL THEN
        ALTER TABLE public.ai_tool_audit OWNER TO ai_rag_owner;
    END IF;
    IF to_regclass('public.ai_knowledge_chunks_id_seq') IS NOT NULL THEN
        ALTER SEQUENCE public.ai_knowledge_chunks_id_seq OWNER TO ai_rag_owner;
    END IF;
    IF to_regclass('public.ai_tool_audit_id_seq') IS NOT NULL THEN
        ALTER SEQUENCE public.ai_tool_audit_id_seq OWNER TO ai_rag_owner;
    END IF;
END
$$;

SET ROLE ai_rag_owner;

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

-- Enforce project/company scope in PostgreSQL as defence in depth.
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

RESET ROLE;

-- Grant only the permissions needed by each optional consumer. The Odoo
-- application is read-only on the shared knowledge table; MCP ingestion/search
-- uses its own restricted login and remains subject to FORCE ROW LEVEL SECURITY.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_rag_mcp') THEN
        EXECUTE 'GRANT USAGE ON SCHEMA public TO ai_rag_mcp';
        EXECUTE 'GRANT SELECT, INSERT, DELETE ON ai_knowledge_chunks TO ai_rag_mcp';
        EXECUTE 'GRANT SELECT, INSERT ON ai_tool_audit TO ai_rag_mcp';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE ai_knowledge_chunks_id_seq TO ai_rag_mcp';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE ai_tool_audit_id_seq TO ai_rag_mcp';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ai_odoo_app') THEN
        EXECUTE 'GRANT USAGE ON SCHEMA public TO ai_odoo_app';
        EXECUTE 'GRANT SELECT ON ai_knowledge_chunks TO ai_odoo_app';
    END IF;
    -- The disposable Odoo 20 CI harness uses the dedicated role name "odoo".
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'odoo') THEN
        EXECUTE 'GRANT USAGE ON SCHEMA public TO odoo';
        EXECUTE 'GRANT SELECT ON ai_knowledge_chunks TO odoo';
    END IF;
END
$$;
