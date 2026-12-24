# AI App Odoo 20

A development-beta AI assistant addon for an existing Odoo 20 database. The addon extends Odoo; it does not replace the ERP platform or provision AI infrastructure.

## Compatibility and prerequisites

- Target: Odoo 20.
- Current documented implementation targets Odoo Community. Enterprise compatibility must be validated separately.
- An Odoo administrator account and permission to install addons.
- One reachable AI provider: Ollama, OpenAI, or Anthropic.
- For Ollama, a separately deployed Ollama service with the selected model available.

## Install from this repository

1. Clone or download this repository on the Odoo host or deployment machine.
2. Add `applications/odoo` to Odoo's `addons_path`.
3. Confirm that `applications/odoo/ai_odoo20` contains `__manifest__.py` and is readable by the Odoo service account.
4. Restart Odoo so it discovers the addon.
5. Sign in as an Odoo administrator, enable Developer Mode, open **Apps**, and choose **Update Apps List**.
6. Search for **AI Odoo 20 App** and install it.

For Docker, mount the addon directory into the container and ensure the mounted parent is included in `addons_path`. The repository's `deployment/` directory is a development environment, not a drop-in configuration for an existing deployment.

## Configure an AI provider

Open **AI Odoo 20 App → AI Setup** as an Odoo system administrator. Select a provider, confirm the model and endpoint, enter an API key for a cloud provider, and select **Test Connection**.

The test sends a real inference request and expects a non-empty response. The tested values are saved only after success. A real request may consume quota or incur a provider charge.

| Provider | Documented default model | Endpoint |
|---|---|---|
| Ollama | `qwen2.5:1.5b` | `http://ollama:11434` |
| OpenAI | `gpt-4.1-mini` | `https://api.openai.com/v1` |
| Anthropic | `claude-sonnet-4-5` | `https://api.anthropic.com` |

The endpoint must be reachable from the Odoo server/container. In Docker, `localhost` refers to the Odoo container itself. The Ollama service hostname works only when that service is reachable on the same Docker network.

## Current implementation

- AI Workspace and chatbot interface/backend endpoint.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint, and API-key configuration.
- Ollama, OpenAI, and Anthropic provider adapters.
- Server-side connection test that verifies generated output.
- Chat retrieval runs through the authenticated user's Odoo ORM environment without elevating business-record access with `sudo`.

## Security notes

- API keys are masked in the settings interface but stored in Odoo system configuration parameters. This addon does not provide an encrypted secrets vault.
- Restrict system-administrator access and protect database backups.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- Validate record rules, model/field allowlists, and multi-company behavior with representative non-admin users.

## Known limitations

- Chat messages are held in browser state and are not persisted as conversation history.
- Responses are non-streaming.
- ERP context retrieval is keyword-routed and limited to allowlisted models and fields.
- Document ingestion, complete RAG, MCP integration, advanced monitoring, provider fallback, and comprehensive multi-company isolation are not yet implemented or validated.
- Production readiness and Enterprise compatibility are not certified.

## Status

**Development beta.** The provider setup, real inference connection test, and chatbot have been exercised in an Odoo 20 test environment. Continue testing on a non-production database before wider use.
