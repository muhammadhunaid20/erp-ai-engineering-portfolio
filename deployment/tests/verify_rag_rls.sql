-- Run as the dedicated non-owner MCP role after applying the knowledge migration.
-- All rows are rolled back; this test never leaves sample content behind.
BEGIN;

DO $$
DECLARE
    is_superuser BOOLEAN;
    can_bypass BOOLEAN;
    odoo_is_superuser BOOLEAN;
    odoo_can_create_db BOOLEAN;
    odoo_can_create_role BOOLEAN;
    odoo_can_bypass BOOLEAN;
    owner_can_login BOOLEAN;
    owner_is_superuser BOOLEAN;
    owner_can_create_db BOOLEAN;
    owner_can_create_role BOOLEAN;
    owner_can_bypass BOOLEAN;
    knowledge_owner TEXT;
    audit_owner TEXT;
    knowledge_rls_enabled BOOLEAN;
    knowledge_rls_forced BOOLEAN;
    audit_rls_enabled BOOLEAN;
    audit_rls_forced BOOLEAN;
    visible_count INTEGER;
BEGIN
    SELECT rolsuper, rolbypassrls
      INTO is_superuser, can_bypass
      FROM pg_roles
     WHERE rolname = current_user;

    IF is_superuser OR can_bypass THEN
        RAISE EXCEPTION 'MCP application role must not be superuser or BYPASSRLS';
    END IF;

    SELECT tableowner INTO knowledge_owner
      FROM pg_tables
     WHERE schemaname = 'public' AND tablename = 'ai_knowledge_chunks';
    SELECT tableowner INTO audit_owner
      FROM pg_tables
     WHERE schemaname = 'public' AND tablename = 'ai_tool_audit';
    IF knowledge_owner <> 'ai_rag_owner' OR audit_owner <> 'ai_rag_owner' THEN
        RAISE EXCEPTION 'Both RAG tables must be owned by the dedicated ai_rag_owner role';
    END IF;
    IF knowledge_owner = current_user THEN
        RAISE EXCEPTION 'MCP application role must not own the knowledge table';
    END IF;

    SELECT c.relrowsecurity, c.relforcerowsecurity
      INTO knowledge_rls_enabled, knowledge_rls_forced
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'public' AND c.relname = 'ai_knowledge_chunks';
    SELECT c.relrowsecurity, c.relforcerowsecurity
      INTO audit_rls_enabled, audit_rls_forced
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'public' AND c.relname = 'ai_tool_audit';

    IF NOT COALESCE(knowledge_rls_enabled, FALSE)
       OR NOT COALESCE(knowledge_rls_forced, FALSE)
       OR NOT COALESCE(audit_rls_enabled, FALSE)
       OR NOT COALESCE(audit_rls_forced, FALSE) THEN
        RAISE EXCEPTION 'Both knowledge and audit tables must ENABLE and FORCE row-level security';
    END IF;

    SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
      INTO odoo_is_superuser, odoo_can_create_db, odoo_can_create_role, odoo_can_bypass
      FROM pg_roles
     WHERE rolname = 'odoo';

    SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
      INTO owner_can_login, owner_is_superuser, owner_can_create_db,
           owner_can_create_role, owner_can_bypass
      FROM pg_roles
     WHERE rolname = 'ai_rag_owner';

    IF odoo_is_superuser OR odoo_can_create_db OR odoo_can_create_role OR odoo_can_bypass
       OR knowledge_owner = 'odoo'
       OR has_database_privilege('odoo', current_database(), 'CREATE')
       OR NOT has_database_privilege('odoo', current_database(), 'CONNECT')
       OR NOT has_database_privilege('odoo', current_database(), 'TEMPORARY')
       OR NOT has_table_privilege('odoo', 'ai_knowledge_chunks', 'SELECT')
       OR has_table_privilege('odoo', 'ai_knowledge_chunks', 'INSERT')
       OR has_table_privilege('odoo', 'ai_knowledge_chunks', 'DELETE') THEN
        RAISE EXCEPTION 'Odoo role must be non-privileged and read-only on the knowledge table';
    END IF;

    IF owner_can_login IS DISTINCT FROM FALSE
       OR owner_is_superuser IS DISTINCT FROM FALSE
       OR owner_can_create_db IS DISTINCT FROM FALSE
       OR owner_can_create_role IS DISTINCT FROM FALSE
       OR owner_can_bypass IS DISTINCT FROM FALSE THEN
        RAISE EXCEPTION 'ai_rag_owner must be a non-login, non-privileged owner role';
    END IF;
END
$$;

SELECT set_config('app.project_key', 'milestone-1-rls-test', true);
SELECT set_config('app.company_id', '101', true);

INSERT INTO ai_knowledge_chunks
    (project_key, company_id, shared_approved, source, content, embedding,
     metadata, content_sha256, chunk_index)
VALUES
    ('milestone-1-rls-test', 101, FALSE, 'rls-company-101', 'company 101',
     ('[' || repeat('0,', 767) || '0]')::vector, '{}'::jsonb, repeat('a', 64), 0);

SELECT set_config('app.company_id', '202', true);

INSERT INTO ai_knowledge_chunks
    (project_key, company_id, shared_approved, source, content, embedding,
     metadata, content_sha256, chunk_index)
VALUES
    ('milestone-1-rls-test', 202, FALSE, 'rls-company-202', 'company 202',
     ('[' || repeat('0,', 767) || '0]')::vector, '{}'::jsonb, repeat('b', 64), 0);

SELECT set_config('app.company_id', '', true);

INSERT INTO ai_knowledge_chunks
    (project_key, company_id, shared_approved, source, content, embedding,
     metadata, content_sha256, chunk_index)
VALUES
    ('milestone-1-rls-test', NULL, TRUE, 'rls-shared-approved', 'approved shared',
     ('[' || repeat('0,', 767) || '0]')::vector, '{}'::jsonb, repeat('c', 64), 0);

DO $$
DECLARE
    visible_count INTEGER;
BEGIN
    BEGIN
        INSERT INTO ai_knowledge_chunks
            (project_key, company_id, shared_approved, source, content, embedding,
             metadata, content_sha256, chunk_index)
        VALUES
            ('milestone-1-rls-test', NULL, FALSE, 'rls-shared-unapproved', 'unapproved shared',
             ('[' || repeat('0,', 767) || '0]')::vector, '{}'::jsonb, repeat('d', 64), 0);
        RAISE EXCEPTION 'RLS allowed unapproved shared knowledge';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;

    PERFORM set_config('app.company_id', '101', true);
    SELECT count(*) INTO visible_count
      FROM ai_knowledge_chunks
     WHERE project_key = 'milestone-1-rls-test';
    IF visible_count <> 2 THEN
        RAISE EXCEPTION 'Company 101 should see its private row and approved shared row; saw %', visible_count;
    END IF;

    PERFORM set_config('app.company_id', '202', true);
    SELECT count(*) INTO visible_count
      FROM ai_knowledge_chunks
     WHERE project_key = 'milestone-1-rls-test';
    IF visible_count <> 2 THEN
        RAISE EXCEPTION 'Company 202 should see its private row and approved shared row; saw %', visible_count;
    END IF;

    PERFORM set_config('app.company_id', '', true);
    SELECT count(*) INTO visible_count
      FROM ai_knowledge_chunks
     WHERE project_key = 'milestone-1-rls-test';
    IF visible_count <> 1 THEN
        RAISE EXCEPTION 'Unscoped retrieval should see only the approved shared row; saw %', visible_count;
    END IF;

    PERFORM set_config('app.project_key', 'another-project', true);
    SELECT count(*) INTO visible_count
      FROM ai_knowledge_chunks
     WHERE project_key = 'milestone-1-rls-test';
    IF visible_count <> 0 THEN
        RAISE EXCEPTION 'Cross-project retrieval returned % rows', visible_count;
    END IF;
END
$$;

SELECT set_config('app.project_key', 'milestone-1-rls-test', true);
INSERT INTO ai_tool_audit
    (project_key, company_id, actor_id, tool_name, decision, reason_code, request_id)
VALUES
    ('milestone-1-rls-test', NULL, 'rls-test', 'knowledge_search',
     'allowed', 'test', 'milestone-1-rls-test-request');

DO $$
DECLARE
    visible_count INTEGER;
BEGIN
    PERFORM set_config('app.project_key', 'another-project', true);
    SELECT count(*) INTO visible_count
      FROM ai_tool_audit
     WHERE request_id = 'milestone-1-rls-test-request';
    IF visible_count <> 0 THEN
        RAISE EXCEPTION 'Cross-project audit query returned % rows', visible_count;
    END IF;
END
$$;

ROLLBACK;
