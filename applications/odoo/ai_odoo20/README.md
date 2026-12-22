# Odoo AI 20 App — Development Beta

A guided AI assistant addon for an existing Odoo 20 Community database. This guide is written for an Odoo administrator or implementer installing the addon for a client.

## Before you begin

- An Odoo 20 Community server and database that you administer.
- Permission to add an addon directory to the Odoo server's `addons_path` and restart/update Odoo.
- One provider ready to use: an accessible Ollama service, or an OpenAI/Anthropic account with an API key.

The addon does not create provider accounts, issue API keys, install Ollama, or download a model. Ask the client's AI/service administrator for the endpoint, model identifier, and (for cloud providers) API key before configuration.

## Install from GitHub

1. Download or clone this repository from GitHub on the Odoo server (or on the deployment machine that supplies its addon files).
2. Copy `applications/odoo/ai_odoo20` into a directory listed in Odoo's `addons_path`. The folder directly under `addons_path` must be named `ai_odoo20` and contain `__manifest__.py`.
3. Ensure the Odoo service account can read the addon files, then restart the Odoo server so it discovers the new addon.
4. Sign in as an Odoo administrator. Enable developer mode, open **Apps**, choose **Update Apps List**, and search for **AI Odoo 20 App**. Remove the default Apps filter if needed.
5. Open the app and select **Activate**. If Odoo reports a missing dependency, confirm the server is running Odoo 20 and that the full addon folder is in `addons_path`.

For a Docker installation, mount the addon folder into the Odoo container and add that mount to the Odoo `addons_path`; restarting the container alone does not make a folder visible inside it. The `deployment/` folder in this repository is a development environment, not a drop-in configuration for an existing customer server.

## Configure the provider

After installation, open **AI Odoo 20 App → AI Setup**. This menu is available to Odoo system administrators. Select a provider, confirm or enter its model and endpoint, provide the API key for a cloud provider, then click **Test Connection**. A success notice means a real prompt was sent and a non-empty response came back; the tested values are saved only after success.

| Provider | Model default | Endpoint default | What you need |
| --- | --- | --- | --- |
| Ollama | `qwen2.5:1.5b` | `http://ollama:11434` | A running Ollama service with that model pulled, reachable from the Odoo server. No API key. |
| OpenAI | `gpt-4.1-mini` | `https://api.openai.com/v1` | Internet access from Odoo, an API key, and access to the selected model. |
| Anthropic | `claude-sonnet-4-5` | `https://api.anthropic.com` | Internet access from Odoo, an API key, and access to the selected model. |

Changing the provider fills in its usual model and endpoint. Confirm these values with the service administrator; providers may change model availability or use a compatible custom endpoint. For Docker, `localhost` refers to the Odoo container itself. Use the service DNS name or host address reachable from that container. The supplied `http://ollama:11434` works only if an Ollama service named `ollama` is on the same Docker network.

## Troubleshooting the connection test

- **Could not reach the selected AI provider:** check the endpoint spelling, DNS/network route, firewall, and whether the service is running. Test from the Odoo server/container, not a browser on your laptop.
- **HTTP error:** check the selected provider, model identifier, API key, and account/model permissions. The app intentionally gives a generic message and does not show provider response bodies or secrets.
- **Ollama responds with an error:** verify the Ollama service has the exact model pulled and available.
- **Connection test succeeds but chat fails:** confirm the saved provider settings and review the Odoo server log for the request failure.

The connection test sends a real inference request. Cloud providers may charge for it or count it against quota.

Provider credentials and settings are stored in Odoo system configuration parameters. The API key field is masked in the settings interface, but configuration parameters are not an encrypted secrets vault. Restrict Odoo system-administrator access and protect database backups accordingly. A future deployment should use an external secret manager where required.

## Current implementation

- AI Workspace and global backend chatbot.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint and API-key configuration.
- Server-side connection test that verifies an actual generated response.
- Ollama, OpenAI and Anthropic provider adapters.
- Chat endpoint uses the authenticated user's Odoo ORM environment for business record retrieval without sudo.

## Important boundaries and limitations

- Installing this addon does not provision an AI server, download model weights, create provider accounts, or generate API keys.
- Ollama must be deployed separately and made reachable from Odoo. The setup screen tests an existing service; it does not install infrastructure.
- The connection test makes a real inference request and may consume provider quota or incur a small API charge.
- API keys are masked in the UI but stored as ordinary Odoo configuration parameters; they are not encrypted at rest by this addon.
- Chat messages are currently held in browser state and are not persisted as conversation history.
- Responses are non-streaming.
- ERP context retrieval is keyword-routed and currently limited to the allowlisted models and fields in the source.
- Document ingestion, complete RAG, MCP integration, advanced monitoring, provider fallback and comprehensive multi-company isolation are not yet implemented or validated.
- Validate on a non-production Odoo 20 database before production use. The addon remains a development beta, not a production-certified application.
