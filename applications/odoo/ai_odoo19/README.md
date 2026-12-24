# AI App Odoo 19

An early Odoo 19 addon foundation for an AI workspace.

## Compatibility

- Target: Odoo 19.
- Community / Enterprise compatibility must be verified in each target environment.
- Use a disposable Odoo 19 database for evaluation.

## Installation

1. Clone or download this repository.
2. Add `applications/odoo` to the Odoo server's addon search path.
3. Ensure the addon directory `ai_odoo19` is readable by the Odoo service.
4. Restart Odoo and update the Apps list.
5. Search for **AI Odoo 19 App** and install it.

The exact service restart and addon-path configuration depend on the deployment method. Do not replace an existing Odoo installation or database to install this addon.

## Current verified scope

- Odoo addon structure and manifest.
- AI workspace menu, list, and form.
- Workspace fields for task name, prompt, response, and state.
- Static checks: Python compilation, manifest parsing, and XML parsing.

## Not yet implemented or validated

- Runtime installation on Odoo 19.
- Live LLM inference and provider configuration.
- Global floating chatbot.
- Document ingestion, embeddings, and end-to-end RAG.
- MCP integration, audit/evaluation framework, and production-grade authorization.

## Security and deployment

This is an alpha development foundation, not a production-ready AI assistant. Validate access rights and install/upgrade behavior on a test database. Never commit provider credentials, production data, or private configuration.

## Status

**Alpha — v0.1.0-alpha.** Static checks only; runtime and feature validation remain outstanding.
