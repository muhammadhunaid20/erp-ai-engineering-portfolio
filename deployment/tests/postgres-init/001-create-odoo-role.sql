-- The disposable Odoo runtime uses a database role, not a PostgreSQL superuser.
CREATE ROLE odoo
    WITH LOGIN
    PASSWORD 'odoo-runtime-test'
    NOCREATEDB
    NOSUPERUSER
    NOCREATEROLE
    NOINHERIT
    NOBYPASSRLS;

-- MCP receives a separate, least-privilege login and never uses the Odoo DB owner.
CREATE ROLE ai_rag_mcp
    WITH LOGIN
    PASSWORD 'ai-rag-runtime-test'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOBYPASSRLS;
