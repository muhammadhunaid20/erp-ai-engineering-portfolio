# AI Odoo 20 App — Beta

An early Odoo 20 addon providing an AI workspace foundation.

## Installation
1. Use a test Odoo 20 database.
2. Copy the `ai_odoo20` directory into an Odoo addons path.
3. Restart the Odoo server.
4. Enable Developer Mode and update the Apps list.
5. Search for **AI Odoo 20 App** and install it.

## Current verified scope
- Odoo addon installation.
- AI workspace menu, list and form.
- Workspace fields for task name, prompt, response and state.

## Not yet implemented or validated
- Live LLM responses and provider configuration.
- Document ingestion and automatic embeddings.
- End-to-end RAG and MCP integration.
- Production-grade project isolation and authorization.

Community/Enterprise compatibility must be tested in each target environment.
This is a development beta, not a production-ready AI assistant.

## Status: alpha (v0.1.0-alpha)

**Tested:** module installed on Odoo 20 with the workspace model and views.
**Not yet tested:** live LLM provider, RAG, MCP integration, audit, full isolation.
