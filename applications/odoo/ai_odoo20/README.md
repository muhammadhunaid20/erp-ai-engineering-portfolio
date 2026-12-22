# AI Odoo 20 App — Beta

An Odoo 20 Community-compatible addon providing an AI workspace and a global conversational assistant in the backend.

## Installation

1. Use a test Odoo 20 database.
2. Place the \`ai_odoo20\` directory in an Odoo addons path.
3. Restart Odoo and update the Apps list.
4. Install or upgrade **AI Odoo 20 App**.

## Current implementation

- AI Workspace menu, list and form.
- Workspace fields for task name, prompt, response and state.
- Global OWL chatbot launcher registered in the Odoo backend main-components area.
- Chat panel available while navigating backend screens.
- Authenticated JSON-RPC endpoint for chat requests.
- Reuses the configured Ollama or Anthropic provider abstraction.
- ERP context retrieval uses the logged-in user's Odoo ORM environment without sudo for business records.

## Provider configuration

The default provider is Ollama, using model \`qwen2.5:1.5b\` and URL \`http://ollama:11434\`. An Ollama service must be reachable at that address, or configure the provider environment variables. Anthropic requires an API key and a supported model configuration.

The chatbot interface can load without a configured provider, but sending a prompt will return a provider configuration or connectivity error until a provider is available.

## Current limitations

- Chat messages are held in the browser component state and are not yet persisted as conversation history.
- Responses are non-streaming.
- The assistant currently answers questions using the existing keyword-routed ERP context retrieval; it does not yet execute ERP write actions or arbitrary tools.
- Document ingestion, automatic embeddings, end-to-end RAG and MCP integration are not yet implemented or validated.
- Multi-company and project-level isolation require additional dedicated tests.
- The global interface and chat endpoint require validation against the exact Odoo 20 build and installed module set.

This is a development beta, not a production-ready AI assistant. Test in a non-production database before use.
