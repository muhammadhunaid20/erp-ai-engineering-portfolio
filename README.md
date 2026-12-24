# ERP AI Engineering Portfolio

A technical portfolio of ERP platform extensions, AI-assisted workflows, integration patterns, and infrastructure experiments.

## AI ERP product family

This repository contains four independent, version-specific AI applications:

| Product | ERP framework | Application path | Current status |
|---|---|---|---|
| **AI App Odoo 19** | Odoo 19 | [ai_odoo19](applications/odoo/ai_odoo19/) | Alpha foundation; static checks only |
| **AI App Odoo 20** | Odoo 20 | [ai_odoo20](applications/odoo/ai_odoo20/) | Workspace/provider foundation; latest chatbot/setup integration remains on develop |
| **AI App ERPNext v15** | ERPNext / Frappe 15 | [ai_erpnext15](applications/erpnext/ai_erpnext15/) | Alpha; basic app and API checks |
| **AI App ERPNext v16** | ERPNext / Frappe 16 | [ai_erpnext16](applications/erpnext/ai_erpnext16/) | Alpha; local Ollama chat tested |

See [PRODUCTS.md](PRODUCTS.md) for the product matrix and [PRODUCT-STATUS.md](PRODUCT-STATUS.md) for implementation boundaries and validation status.

## Product design principles

- Four separate installable applications, each targeting its stated ERP major version.
- Native integration with Odoo or Frappe rather than replacing the ERP framework.
- Provider configuration and inference performed on the server side.
- ERP record access must respect the current authenticated user's permissions.
- No AI-generated business transaction is executed automatically.
- Version compatibility and security behavior must be tested independently.

## Current capability direction

The product family is being developed toward configurable AI providers, a floating ERP assistant, current-screen context, permission-aware retrieval, knowledge assistance, RAG, MCP integrations, auditability, and evaluation/guardrail workflows. These are target capabilities, not a claim that every feature is implemented in all four applications.

## Repository areas

- `applications/odoo/` — Odoo 19 and Odoo 20 addons.
- `applications/erpnext/` — ERPNext 15 and ERPNext 16 Frappe apps.
- `docs/` — architecture, engineering decisions, and implementation notes.
- `tests/` — shared or integration-level test material where applicable.

## Development and validation

Use a dedicated test database/site for installation and upgrade checks. Review the README inside the target application before installing it. Do not deploy alpha or beta software to production without a separate security, permissions, backup, and recovery review.

All examples should use synthetic data. Do not commit credentials, API keys, production data, private configuration files, or environment-specific secrets.

## Portfolio documentation

- [Four AI ERP products](PRODUCTS.md)
- [Product implementation status](PRODUCT-STATUS.md)
- [Portfolio overview](PORTFOLIO.md)
- [Scalable ERP and AI architecture](docs/architecture/SCALABLE-ERP-AI-PLATFORM.md)
