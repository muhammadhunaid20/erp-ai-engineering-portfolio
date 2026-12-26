# AI App Odoo 20

A development-beta AI assistant addon for an existing Odoo 20 installation. It extends Odoo; it does not replace, provision, or distribute the ERP platform.

## Compatibility and prerequisites

- Target: Odoo 20.
- Current documented implementation targets Odoo Community. Enterprise compatibility must be validated separately.
- An existing Odoo 20 instance and administrator access to install/upgrade addons.
- One reachable AI provider: Ollama, OpenAI, or Anthropic.
- PostgreSQL 16 with pgvector extension files available. Use a pgvector-capable PostgreSQL image (the repository development stack uses `pgvector/pgvector:pg16`).
- The PostgreSQL role used by Odoo must be allowed to create the `vector` extension, or a database administrator must pre-provision it in the target database before addon installation/upgrade.

## Install into an existing Odoo 20 instance

1. Clone this repository on the deployment machine or download the source archive.
2. Add the repository's `applications/odoo` directory to the existing Odoo `addons_path`.
3. Confirm `applications/odoo/ai_odoo20/__manifest__.py` is readable by the Odoo service account.
4. Confirm pgvector is installed and the target Odoo database can use the `vector` extension.
5. Restart the existing Odoo service using its normal deployment procedure.
6. Sign in as an Odoo administrator, enable Developer Mode, open **Apps**, and choose **Update Apps List**.
7. Search for **AI Odoo 20 App** and install it.

For containerized installations, mount only the addon directory (or the parent addon directory) into the existing Odoo container and ensure the mount is included in `addons_path`. Do not replace the existing Odoo image, database, volumes, or Compose project. The PostgreSQL service must support pgvector; do not create a second database or PostgreSQL service just for this addon.

The optional repository development harness is documented in [deployment/README.md](../../../deployment/README.md); it is not required for installation into an existing Odoo instance.

## Configure an AI provider

Open **AI Odoo 20 App → AI Setup** as an Odoo system administrator. Select a provider, confirm the model and endpoint, enter an API key for a cloud provider, and select **Test Connection**.

The test sends a real inference request and expects a non-empty response. The tested values are saved only after success. A real request may consume quota or incur a provider charge.

| Provider | Documented default model | Endpoint |
|---|---|---|
| Ollama | `qwen2.5:1.5b` | `http://ollama:11434` |
| OpenAI | `gpt-4.1-mini` | `https://api.openai.com/v1` |
| Anthropic | `claude-sonnet-4-5` | `https://api.anthropic.com` |

The endpoint must be reachable from the Odoo server/container. In Docker, `localhost` refers to the Odoo container itself. The Ollama hostname works only when the ERP backend and Ollama share a reachable network.

## RAG and pgvector

The Odoo addon provisions the `ai_knowledge_chunks` table, pgvector extension, cosine-search index and project/company row-security policy automatically:

- On a fresh addon installation, the manifest's post-install hook creates the schema.
- On an existing installation, upgrade the addon to the current manifest version (currently `20.0.1.12.0`). The `20.0.1.9.0` forward migration provisions the RAG schema for databases that had already recorded version `20.0.1.8.0` before that migration was introduced; normal module loading creates newly added Odoo models and views.
- The schema is created in the existing Odoo database. No second database, container, or PostgreSQL service is required.
- The default embedding model is `nomic-embed-text` and must return 768 dimensions, matching `VECTOR(768)`.
- Configure `ai_odoo20.rag_ollama_url`, `ai_odoo20.embedding_model`, and `ai_odoo20.rag_project_key` through Odoo system parameters when non-default values are needed.

The shared schema remains documented in [ai-platform/mcp/migrations/001_knowledge_and_audit.sql](../../../ai-platform/mcp/migrations/001_knowledge_and_audit.sql). The Odoo addon creates only the knowledge table and its indexes/policy; it does not create or alter the separate MCP audit table.

The pgvector extension is an installation prerequisite. After schema provisioning, knowledge retrieval is optional at request time: if the embedding endpoint or knowledge query is unavailable, the chat controller rolls back the retrieval savepoint, logs the failure, and continues using the authorized ERP context and configured LLM provider. A retrieval failure must not abort the Odoo request transaction.

The separate MCP knowledge service is documented in [ai-platform/mcp/README.md](../../../ai-platform/mcp/README.md). It uses stdio transport and is not a public network service. MCP ERP-record reads intentionally fail closed until verified delegated identity and Odoo ACL/record-rule context are available.

## Current implementation

- AI Workspace and floating chatbot interface/backend endpoint.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint, and API-key configuration.
- Ollama, OpenAI, and Anthropic provider adapters.
- Server-side connection test that verifies generated output.
- Chat retrieval uses the authenticated user's Odoo ORM environment without elevating business-record access with `sudo`.
- Chatbot augments authorized ERP context with relevant pgvector knowledge chunks using Ollama embeddings.
- Missing or unavailable RAG retrieval service degrades gracefully after the database schema has been provisioned.
- Privacy-preserving chat audit events record request ID, user, company, event type, status, and duration; prompts, answers, record identifiers, and business payloads are not stored.
- The browser contributes only a short page-title label as untrusted context. Active search filters, record IDs, and report date filters are not automatically captured or treated as verified context.
- Community Payroll is explicitly out of scope; payroll/salary questions are rejected before any LLM or ERP-record retrieval.

## Security notes and known limitations

- API keys are masked in the settings interface but stored in Odoo system configuration parameters. This addon does not provide an encrypted secrets vault.
- Restrict system-administrator access and protect database backups.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- Production database roles, RLS policies, and cross-company isolation require independent hardening and adversarial tests.
- Validate model/field allowlists, record rules, and multi-company behavior with representative non-admin users.
- Chat prompts and responses are held in browser state and are not persisted as conversation history; only minimal audit metadata is persisted for system administrators. Responses are non-streaming.
- End-to-end runtime behavior and security isolation require live verification.
- Trial Balance versus Stock Balance/Inventory Valuation report-engine reconciliation is not implemented. The assistant must state this limitation and must not estimate totals or discrepancies from bounded ORM samples.
- Production readiness and Enterprise compatibility are not certified.

## Status

**Development beta.** Provider setup and a real inference connection test have been exercised in an Odoo 20 test environment. The RAG schema is provisioned by the addon, but live retrieval, multi-user security isolation, and production deployment still require runtime verification. Test on a non-production database before wider use.

## Automated local chatbot regression loop

From the repository root, pull the test branch and run the authenticated WSL smoke suite against the existing Odoo instance:

```bash
git pull origin fix/odoo20-rag-schema-and-chat-fallback
read -r -p "Odoo database: " ODOO_DB
read -r -p "Odoo login: " ODOO_LOGIN
read -r -s -p "Odoo password: " ODOO_PASSWORD; echo
export ODOO_DB ODOO_LOGIN ODOO_PASSWORD
python3 deployment/scripts/odoo20_chat_loop.py
unset ODOO_PASSWORD
```

The runner calls the real `/ai_odoo20/chat` JSON-RPC route using an authenticated Odoo session. It exercises greeting latency, session/company context, reporting-date handling, and the safe limitation for Trial Balance versus Stock Balance/Inventory Valuation. It appends actual responses to `odoo20-chat-results.jsonl`; treat this file as confidential and do not commit it. Run the context test using a least-privilege account as well as an administrator. The runner's heuristic labels are review flags, not proof of semantic correctness or ACL/record-rule enforcement; validate access using Odoo test users and source records.
