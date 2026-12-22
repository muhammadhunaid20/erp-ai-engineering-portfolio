# AI Odoo 20 App — Development Beta

A plug-and-configure Odoo 20 Community addon with a backend AI assistant and guided provider setup.

## Intended setup experience

1. Install the addon in an existing Odoo 20 database.
2. Open **AI Odoo 20 App → AI Setup** as an Odoo system administrator.
3. Select Ollama, OpenAI or Anthropic.
4. Enter the model and service endpoint; enter an API key for cloud providers.
5. Select **Test Connection**. The addon sends a short test prompt to verify that the provider can generate a response.
6. Use the assistant after the test succeeds.

No Odoo core modifications or separate provider-specific addon are required. The addon does not install or provision Ollama itself: an Ollama service must already be reachable from the Odoo server. Cloud providers require an account and API key. For Docker deployments, the endpoint must be reachable from inside the Odoo container, not merely from the user's browser.

## Provider support

- Ollama: local or on-premises model service; default endpoint `http://ollama:11434`; default model `qwen2.5:1.5b`.
- OpenAI: API key and model identifier required; default model `gpt-4.1-mini`.
- Anthropic: API key and model identifier required; default model `claude-sonnet-4-5`.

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

## Deployment note

For a containerized deployment, configure the provider URL from the Odoo container's network perspective. For example, `http://ollama:11434` works only when a reachable Docker service named `ollama` is attached to the same network. Do not assume `localhost` inside the Odoo container refers to the host machine.
