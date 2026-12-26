-- The disposable Odoo runtime uses a database role, not a PostgreSQL superuser.
CREATE ROLE odoo
    WITH LOGIN
    PASSWORD 'odoo-runtime-test'
    CREATEDB
    NOSUPERUSER
    NOCREATEROLE
    NOBYPASSRLS;
