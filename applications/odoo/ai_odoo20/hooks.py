"""Provision the Odoo addon's project/company-scoped pgvector store."""


def ensure_knowledge_schema(cr):
    """Create the optional RAG schema in the existing Odoo database, idempotently."""
    cr.execute("CREATE EXTENSION IF NOT EXISTS vector")
    cr.execute("""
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
        )
    """)
    cr.execute("""
        CREATE INDEX IF NOT EXISTS ai_knowledge_project_company_idx
        ON ai_knowledge_chunks(project_key, company_id)
    """)
    cr.execute("""
        CREATE INDEX IF NOT EXISTS ai_knowledge_embedding_hnsw_idx
        ON ai_knowledge_chunks USING hnsw (embedding vector_cosine_ops)
    """)
    cr.execute("ALTER TABLE ai_knowledge_chunks ENABLE ROW LEVEL SECURITY")
    cr.execute("ALTER TABLE ai_knowledge_chunks FORCE ROW LEVEL SECURITY")
    cr.execute("DROP POLICY IF EXISTS ai_knowledge_project_company_policy ON ai_knowledge_chunks")
    cr.execute("""
        CREATE POLICY ai_knowledge_project_company_policy
        ON ai_knowledge_chunks
        USING (
            project_key = current_setting('app.project_key', true)
            AND (
                company_id IS NULL
                OR company_id = NULLIF(current_setting('app.company_id', true), '')::BIGINT
            )
        )
        WITH CHECK (
            project_key = current_setting('app.project_key', true)
            AND (
                company_id IS NULL
                OR company_id = NULLIF(current_setting('app.company_id', true), '')::BIGINT
            )
        )
    """)


def post_init_hook(env):
    """Odoo fresh-install hook; module upgrades use the versioned migration."""
    ensure_knowledge_schema(env.cr)
