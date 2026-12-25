# AI App Odoo 20

A development-beta AI assistant addon for an existing Odoo 20 database. The
addon extends Odoo; it does not replace the ERP platform or provision AI
infrastructure.

## Compatibility and prerequisites

- Target: Odoo 20.
- Current documented implementation targets Odoo Community. Enterprise
  compatibility must be validated separately.
- An Odoo administrator account and permission to install addons.
- One reachable AI provider: Ollama, OpenAI, or Anthropic.
- For the pgvector RAG path, PostgreSQL must have the knowledge schema from
  `ai-platform/mcp/migrations/001_knowledge_and_audit.sql`, and Ollama must have
  the `nomic-embed-text` embedding model available.

## Install from this repository

1. Clone or download this repository on the Odoo host or deployment machine.
2. Add `applications/odoo` to Odoo's `addons_path`.
3. Confirm that `applications/odoo/ai_odoo20` contains `__manifest__.py` and
   is readable by the Odoo service account.
4. Restart Odoo so it discovers the addon.
5. Sign in as an Odoo administrator, enable Developer Mode, open **Apps**, and
   choose **Update Apps List**.
6. Search for **Odoo AI 20 App** and install it.

For Docker, mount the addon directory into the container and ensure the
mounted parent is included in `addons_path`. The repository's
`deployment/compose.yaml` is a development environment, not a drop-in
configuration for an existing deployment. See [deployment/README.md](../../../deployment/README.md).

## Configure an AI provider

Open **AI Odoo 20 App → AI Setup** as an Odoo system administrator. Select a
provider, confirm the model and endpoint, enter an API key for a cloud
provider, and select **Test Connection**.

The test sends a real inference request and expects a non-empty response. The
tested values are saved only after success. A real request may consume quota
or incur a provider charge.

| Provider | Documented default model | Endpoint |
|---|---|---|
| Ollama | `qwen2.5:1.5b` | `http://ollama:11434` |
| OpenAI | `gpt-4.1-mini` | `https://api.openai.com/v1` |
| Anthropic | `claude-sonnet-4-5` | `https://api.anthropic.com` |

The endpoint must be reachable from the Odoo server/container. In Docker,
`localhost` refers to the Odoo container itself. The Ollama service hostname
works only when that service is reachable on the same Docker network.

## RAG runtime configuration

The Odoo chatbot retrieval helper reads these Odoo system parameters, with
the following development defaults:

| Odoo system parameter | Default |
|---|---|
| `ai_odoo20.rag_ollama_url` | `http://ollama:11434` |
| `ai_odoo20.embedding_model` | `nomic-embed-text` |
| `ai_odoo20.rag_project_key` | `project_a` |

The embedding model must return 768-dimensional vectors to match the
`VECTOR(768)` database column. The RAG query is executed through the current
Odoo database cursor and applies the configured project key and current
company filter. Shared chunks with a null company are also eligible.

The MCP knowledge ingestion/search service is a separate stdio component.
See [ai-platform/mcp/README.md](../../../ai-platform/mcp/README.md) for ingestion
and MCP tool setup. The MCP server is not exposed as a public network service.

## Current implementation

- AI Workspace and chatbot interface/backend endpoint.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint, and API-key configuration.
- Ollama, OpenAI, and Anthropic provider adapters.
- Server-side connection test that verifies generated output.
- Chat retrieval runs through the authenticated user's Odoo ORM environment
  without elevating business-record access with `sudo`.
- Chatbot augments authorized ERP context with relevant pgvector knowledge
  chunks using Ollama embeddings.
- MCP knowledge search, controlled ingestion, and audit/schema tooling are
  implemented separately; delegated MCP ERP-record reads intentionally fail
  closed until verified user identity and Odoo ACL/record-rule context exist.

## Security notes and known limitations

- API keys are masked in the settings interface but stored in Odoo system
  configuration parameters. This addon does not provide an encrypted secrets
  vault.
- Restrict system-administrator access and protect database backups.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- The RAG helper uses Odoo's database connection and company context, but the
  production database role, RLS policies, and cross-company isolation still
  require independent hardening and adversarial tests.
- Validate model/field allowlists, record rules, and multi-company behavior
  with representative non-admin users.
- Chat messages are held in browser state and are not persisted as conversation
  history; responses are non-streaming.
- The chatbot and RAG integration still require an end-to-end live browser test
  against the deployed Compose stack before being considered verified.
- Production readiness and Enterprise compatibility are not certified.

## Status

**Development beta.** Provider setup and a real inference connection test have
been exercised in an Odoo 20 test environment. The pgvector retrieval code is
integrated into the chatbot; end-to-end runtime behavior and security isolation
remain subject to live verification. Test on a non-production database before
wider use.
