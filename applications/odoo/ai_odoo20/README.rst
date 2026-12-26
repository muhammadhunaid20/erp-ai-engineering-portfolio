AI Odoo 20
==========

AI Odoo 20 provides a floating assistant throughout the Odoo 20 backend.

Features
--------

* Authenticated assistant conversations with owner and active-company isolation.
* Provider configuration and connection testing for Ollama, OpenAI, and Anthropic.
* Permission-aware ERP context using the current Odoo user's ORM access.
* Project- and company-scoped knowledge retrieval with approved shared documents.
* Bounded inventory valuation-linkage and optional queue-job diagnostics.
* Payload-free audit events and response citation validation.

Security
--------

The assistant does not bypass Odoo access rights or record rules. Provider settings
are restricted to system administrators. MCP ERP-record tools remain disabled
until delegated caller identity and Odoo authorization can be verified.

Installation
------------

Install the AI Odoo 20 addon in an Odoo 20 database. Configure the shared AI
services and provider endpoint from the AI Odoo 20 settings. Run the provider
connection test before saving configuration.

The floating assistant is available throughout the backend. Conversation history
is managed from the assistant; the workspace model stores completed turns.
