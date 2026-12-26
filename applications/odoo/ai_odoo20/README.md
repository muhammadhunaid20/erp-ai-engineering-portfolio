# AI App Odoo 20

A development-beta AI assistant addon for an existing Odoo 20 installation. It extends Odoo; it does not replace, provision, or distribute the ERP platform.

## Compatibility and prerequisites

- Target: Odoo 20.
- Current documented implementation targets Odoo Community. Enterprise compatibility must be validated separately.
- An existing Odoo 20 instance and administrator access to install/upgrade addons.
- One reachable AI provider: Ollama, OpenAI, or Anthropic.
- PostgreSQL must have the pgvector extension files available (the repository's `pgvector/pg16` image does).

## Install into an existing Odoo 20 instance

1. Clone this repository on the deployment machine or download the source archive.
2. Add the repository's `applications/odoo` directory to the existing Odoo `addons_path`.
3. Confirm `applications/odoo/ai_odoo20/__manifest__.py` is readable by the Odoo service account.
4. Restart the existing Odoo service using its normal deployment procedure.
5. Sign in as an Odoo administrator, enable Developer Mode, open **Apps**, and choose **Update Apps List**.
6. Search for **AI Odoo 20 App** and install it.

For containerized installations, mount only the addon directory (or the parent addon directory) into the existing Odoo container and ensure the mount is included in `addons_path`. Do not replace the existing Odoo image, database, volumes, or Compose project.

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
- On an existing installation, upgrade the addon to version `20.0.1.9.0`; the versioned post-migration creates the same schema.
- The schema is created in the existing Odoo database. No second database, container, or PostgreSQL service is required.
- The default embedding model is `nomic-embed-text` and must return 768 dimensions, matching `VECTOR(768)`.
- Configure `ai_odoo20.rag_ollama_url`, `ai_odoo20.embedding_model`, and `ai_odoo20.rag_project_key` through Odoo system parameters when non-default values are needed.

The shared schema remains documented in [ai-platform/mcp/migrations/001_knowledge_and_audit.sql](../../../ai-platform/mcp/migrations/001_knowledge_and_audit.sql). The Odoo addon creates only the knowledge table and its indexes/policy; it does not create or alter the separate MCP audit table.

Knowledge retrieval is optional. If embeddings, pgvector, or the knowledge table are unavailable, the chat request rolls back the retrieval savepoint, logs the failure, and continues using the authorized ERP context and configured LLM provider. A retrieval failure must not abort the Odoo request transaction.

The separate MCP knowledge service is documented in [ai-platform/mcp/README.md](../../../ai-platform/mcp/README.md). It uses stdio transport and is not a public network service. MCP ERP-record reads intentionally fail closed until verified delegated identity and Odoo ACL/record-rule context are available.

## Current implementation

- AI Workspace and chatbot interface/backend endpoint.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint, and API-key configuration.
- Ollama, OpenAI, and Anthropic provider adapters.
- Server-side connection test that verifies generated output.
- Chat retrieval uses the authenticated user's Odoo ORM environment without elevating business-record access with `sudo`.
- Chatbot augments authorized ERP context with relevant pgvector knowledge chunks using Ollama embeddings.
- Missing or unavailable RAG storage is isolated from the main Odoo transaction and degrades gracefully.

## Security notes and known limitations

- API keys are masked in the settings interface but stored in Odoo system configuration parameters. This addon does not provide an encrypted secrets vault.
- Restrict system-administrator access and protect database backups.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- Production database roles, RLS policies, and cross-company isolation require independent hardening and adversarial tests.
- Validate model/field allowlists, record rules, and multi-company behavior with representative non-admin users.
- Chat messages are held in browser state and are not persisted as conversation history; responses are non-streaming.
- End-to-end runtime behavior and security isolation require live verification.
- Production readiness and Enterprise compatibility are not certified.

## Status

**Development beta.** Provider setup and a real inference connection test have been exercised in an Odoo 20 test environment. The RAG schema is now installed/upgraded with the addon, but live retrieval and security isolation still require runtime verification. Test on a non-production database before wider use.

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

The runner calls the real `/ai_odoo20/chat` JSON-RPC route using an authenticated Odoo session. It exercises greeting, session context, reporting date, Trial Balance versus Stock Balance, and a payroll-permission boundary. It appends actual responses to `odoo20-chat-results.jsonl`; treat this file as confidential and do not commit it. Run the payroll test with a least-privilege account. Heuristic labels are review flags, not proof of correctness; validate report figures against Odoo's source reports.
