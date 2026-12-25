# Portable AI infrastructure and application deployment

This repository delivers custom AI applications, adapters and shared AI engineering services. It does not provision standard ERP distributions. ERP adapters target compatible, already-existing host installations. The optional Odoo Compose stack is a disposable integration-test host.

## Requirements

- Docker Engine with Docker Compose v2
- Git
- Sufficient disk space for Docker images and AI models

## 1. Configure Odoo

From the repository root:

    cp deployment/.env.example deployment/.env
    chmod 600 deployment/.env

Edit deployment/.env and set a unique strong POSTGRES_PASSWORD.
Never commit deployment/.env.

## 2. Start shared Ollama

Run:

    ./deployment/start-ai-services.sh

This creates the shared Docker network and persistent model volume if missing,
starts one Ollama container, and downloads:

- qwen2.5:1.5b
- nomic-embed-text

Ollama is available to containers on ai_shared at:

    http://ollama:11434

## 3. Start Odoo 20

Run:

    docker compose --env-file deployment/.env -f deployment/compose.yaml config --quiet
    docker compose --env-file deployment/.env -f deployment/compose.yaml up -d
    docker compose --env-file deployment/.env -f deployment/compose.yaml ps

Odoo is available at http://localhost:8069.
The addon is mounted from applications/odoo/ai_odoo20.

PostgreSQL and Odoo filestore persist in Docker named volumes.

## 4. ERPNext 15 and 16

Install each addon into its matching Frappe bench using its application README.
The ERPNext backend container must be connected to the external Docker network
ai_shared to use the shared Ollama service.

Configure the appropriate site setting:

    http://ollama:11434

Do not create another Ollama container for either ERPNext version.

## 5. MCP platform

Copy ai-platform/mcp/.env.example to ai-platform/mcp/.env and configure credentials.
The MCP process must run somewhere that can resolve its configured database,
Odoo, and Ollama endpoints. The example Docker service names only work when
the MCP process shares the relevant Docker network.

Apply the documented SQL migration to the intended database before using
knowledge tools. Review database roles, RLS policies, and actor/company
authorization before production use.

## 6. Verify

    docker compose -f deployment/ai-services.compose.yaml ps
    docker exec ollama ollama list
    curl -s -o /dev/null -w "Odoo HTTP %{http_code}\n" http://localhost:8069/web/login

Test provider inference and user-level ERP permissions separately.

## Fresh laptop

Clone this repository, install Docker, and run the shared AI bootstrap. Connect only the existing application runtime that needs AI access. Use the optional Odoo Compose host solely for isolated integration testing.

Database contents and Odoo filestore are local runtime data, not source-code
deliverables. Ollama models are downloaded into the persistent ollama_data
volume and are not stored in Git.

Never commit credentials, local .env files, database dumps, or private data.
