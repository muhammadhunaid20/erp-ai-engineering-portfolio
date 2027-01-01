# Optional shared AI services

This directory deploys reusable AI infrastructure. It does **not** install Odoo, ERPNext, or any other standard ERP platform.

ERP adapters in `applications/` are installed into an existing, separately managed ERP environment. You may use an existing AI provider instead of deploying the local services described here.

## Requirements

- Git
- Docker Engine and Docker Compose v2
- Bash (for the bootstrap script)
- Disk space for the Ollama image and model weights

## Start one shared Ollama service

From the repository root:

```bash
./deployment/start-ai-services.sh
```

The script creates/reuses the `ai_shared` Docker network and `ollama_data` named volume, starts one Ollama container, waits for its API to become ready, and pulls:

- `qwen2.5:1.5b` — development chat model
- `nomic-embed-text` — embeddings model

Model downloads are stored in the Docker volume, not in Git. Re-running the script reuses the volume and already-downloaded model layers.

The default endpoint for containers attached to `ai_shared` is `http://ollama:11434`. The endpoint must be reachable from the ERP backend, not merely from a browser. For an existing ERP deployment, attach only its backend service to the shared network using your deployment's normal change process. Do not create a second Ollama instance for each ERP adapter.

## Existing ERP installation

1. Confirm the installed ERP major version.
2. Follow the matching adapter README under `applications/erpnext/` or `applications/odoo/`.
3. Mount, copy, or install only the adapter directory into the existing platform's supported addon/app path.
4. Restart/reload the existing ERP using its normal operational procedure.
5. Configure the provider endpoint in the ERP adapter's settings.
6. Test with a non-production account and database.

The optional development Compose file at `deployment/compose.yaml` is a disposable Odoo 20 integration harness only. It is not required to install the addon into an existing Odoo deployment and must not be used to replace or modify an existing production stack.

## Verify shared AI services

```bash
docker compose -f deployment/ai-services.compose.yaml ps
docker exec ollama ollama list
docker network inspect ai_shared
```

From an attached backend container, verify that `http://ollama:11434/api/tags` is reachable. Test real inference and user-level ERP permissions separately.

## Configuration and secrets

- The local Ollama service does not require an API key by default.
- Cloud-provider credentials belong in the ERP adapter's supported secret configuration, not in source control.
- Keep local `.env` files, credentials, database dumps, filestores and private business data out of Git.
- Do not expose Ollama's unauthenticated API directly to the public internet.

## Reproducibility boundaries

Image tags (`ollama/ollama:latest`, `odoo:20.0`, `pgvector/pgvector:pg16`) and Ollama model tags are mutable; they are not release pins. For a release, set `OLLAMA_IMAGE`, `ODOO_IMAGE` and `POSTGRES_IMAGE` to digests and record the model IDs, as described in [the operations runbook](../docs/OPERATIONS-RUNBOOK.md#pin-images-for-a-release). Docker volumes and model weights are machine-local runtime artifacts and are intentionally not copied through Git.

## Odoo 20 disposable harness: least-privilege database login

The Odoo web container must **not** connect as the PostgreSQL bootstrap account. In this disposable integration harness, PostgreSQL keeps the initial `odoo` role as the cluster administrator for database administration and health checks; the Odoo application connects as the separate `ai_odoo_app` login, which is not a superuser and cannot create roles or databases or bypass row-level security.

Before you start: the knowledge migration must be applied, and the shared Ollama service with both models must run on the same Docker network, because the last step makes a live model call. The MCP login `ai_rag_mcp` is optional. A stack made by `setup-odoo20-dev.sh` already has the restricted login; use this script there only to change its password.

1. Copy `deployment/.env.example` to `deployment/.env` and set a unique `POSTGRES_PASSWORD`. The provisioning script generates and writes a separate random `ODOO_DB_PASSWORD`; do not reuse the administrator password.
2. From the repository root, run:

   ```bash
   bash ./deployment/provision-odoo-runtime-role.sh
   ```

3. The script creates a fresh custom-format database backup, stops only the Odoo web service, creates/updates the restricted login, leaves the database owned by the bootstrap administrator, grants the runtime login only database CONNECT/TEMPORARY and schema USAGE/CREATE privileges, transfers only non-extension application tables/sequences/views previously owned by the bootstrap role, leaves pgvector and its extension objects administrator-owned, grants the Odoo runtime role read-only access to `ai_knowledge_chunks`, verifies that both RAG tables remain owned by `ai_rag_owner`, and upgrades the addon using the restricted login.
4. The script then starts the Odoo web service with `ai_odoo_app`. The PostgreSQL bootstrap account remains available for administration and the database health check.

The script does not run `docker compose down`, remove volumes, delete the database, or replace the PostgreSQL/Odoo stack. Keep the generated `deployment/.env`, its backup, and database dumps private. Never paste their contents into chat or commit them.

For an existing production Odoo deployment, do not run this disposable-harness script blindly. Provision an equivalent dedicated database role through the deployment's approved DBA/change process and grant only the privileges required by that deployment.
