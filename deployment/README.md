# Odoo 20 AI development stack

This Compose project is the reproducible local development stack for the
Odoo 20 addon, PostgreSQL with pgvector, and one shared Ollama service.

## 1. Configure secrets

From the repository root:

```bash
cp deployment/.env.example deployment/.env
chmod 600 deployment/.env
```

Edit `deployment/.env` and set a unique strong `POSTGRES_PASSWORD`.
The real `.env` file is ignored by Git. Never commit passwords, API keys,
database dumps, or provider credentials.

## 2. Start the services

Run from the repository root:

```bash
docker compose --env-file deployment/.env -f deployment/compose.yaml config --quiet
docker compose --env-file deployment/.env -f deployment/compose.yaml up -d
docker compose --env-file deployment/.env -f deployment/compose.yaml ps
```

Services:
- `web`: Odoo 20 at http://localhost:8069
- `db`: PostgreSQL 16 with pgvector image
- `ollama`: private Docker-network Ollama endpoint at http://ollama:11434

The addon is bind-mounted from `applications/odoo/ai_odoo20`; source changes
are therefore reflected in the container. PostgreSQL, Odoo filestore, and
Ollama models persist in named Docker volumes.

## 3. Download models once

```bash
docker compose --env-file deployment/.env -f deployment/compose.yaml exec ollama ollama pull qwen2.5:1.5b
docker compose --env-file deployment/.env -f deployment/compose.yaml exec ollama ollama pull nomic-embed-text
```

The chat model and embedding model serve different purposes. The embedding
model must remain compatible with the database's `VECTOR(768)` column.

## 4. Configure Odoo

Install the `AI Odoo 20 App` addon. As an Odoo system administrator, open
**AI Odoo 20 App → AI Setup** and select Ollama:
- Endpoint: `http://ollama:11434`
- Chat model: `qwen2.5:1.5b`

Use **Test Connection** to save the provider settings after a successful
inference request.

The RAG retrieval defaults are:
- `ai_odoo20.rag_ollama_url`: `http://ollama:11434`
- `ai_odoo20.embedding_model`: `nomic-embed-text`
- `ai_odoo20.rag_project_key`: `project_a`

These are Odoo database system parameters, not Docker environment variables.
They can be overridden by an Odoo administrator through a controlled
configuration procedure. The retrieval query uses the current Odoo database
transaction and current company context.

## 5. PostgreSQL and MCP

The Compose database service is reachable to sibling containers as `db`.
The MCP server is intentionally not started as a public network service:
it uses stdio transport and should be launched by a trusted MCP host. Configure
its local `mcp-platform/.env` from `.env.example`, using the actual database
credentials and service DNS appropriate to where the MCP process runs.

Apply `mcp-platform/migrations/001_knowledge_and_audit.sql` to the intended
Odoo AI database before using the knowledge tools. Do not assume the schema
or RLS is production-hardened: production requires a non-owner database role,
tested RLS policies, secret management, and verified actor/company context.

## 6. Verify runtime

```bash
docker compose --env-file deployment/.env -f deployment/compose.yaml ps
docker compose --env-file deployment/.env -f deployment/compose.yaml logs --tail=100 db web ollama
docker compose --env-file deployment/.env -f deployment/compose.yaml exec ollama ollama list
```

For a complete application check, sign in to Odoo, test the provider connection,
then send a chatbot question whose answer is present in an approved knowledge
chunk. Also test with a non-administrator user and confirm that no unauthorized
ERP records are disclosed.

## Important credential rotation note

If a database password was previously committed to Git, changing the Compose
file does not rotate the password in an existing PostgreSQL data volume.
Rotate the PostgreSQL role password and update the local `deployment/.env`
to the same new value. Treat any previously committed password as exposed.
