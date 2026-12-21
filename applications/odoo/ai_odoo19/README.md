# AI ERP Application — Odoo 19 adapter

An independently installable Odoo 19 adapter for the unified AI ERP Application.
It provides a workspace UI, provider abstraction and permission-filtered ERP
context for supported business prompts.

## Installation
1. Use a test Odoo 19 database.
2. Copy the `ai_odoo19` directory into an Odoo addons path.
3. Restart the Odoo server.
4. Enable Developer Mode and update the Apps list.
5. Search for **AI Odoo 19 App** and install it.

## Current adapter scope
- Odoo 19 manifest, workspace menu, list and form.
- Anthropic and Ollama provider clients with generic, secret-safe failures.
- Workspace records are owned by their creator and restricted by an Odoo record rule.
- Business reads use the active user's ORM environment and do not call `sudo()`.
- Retrieved data is capped at 500 recent records per selected model.

## Not yet implemented or validated
- Installation, upgrade and uninstall in a real Odoo 19 Community or Enterprise database.
- Live Odoo workspace action and provider call in Odoo 19.
- Document ingestion and automatic embeddings.
- End-to-end RAG and MCP integration.
- Production-grade project isolation and authorization.

Community/Enterprise compatibility must be tested in each target environment.
Provider settings use `ai_odoo19.llm_provider` and `ai_odoo19.model` system
parameters. Keep `ai_odoo19.anthropic_api_key` restricted to administrators;
environment variables `LLM_PROVIDER`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`,
`OLLAMA_BASE_URL` and `OLLAMA_MODEL` are also supported.

This adapter is a development alpha, not a production-ready AI assistant.

## Status: alpha (v0.1.0-alpha)

**Automated checks:** provider success/error handling, manifest, ACL schema,
owner rule structure, Python compilation and XML parsing.
**Not tested:** runtime install or feature behavior on Odoo 19 Community/Enterprise.
