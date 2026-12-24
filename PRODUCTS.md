# AI ERP Products

The repository contains exactly four independent AI ERP applications. Each adapter targets a specific ERP major version and is maintained and validated separately.

| Product | ERP version | Framework / edition | Source |
|---|---|---|---|
| **AI App Odoo 19** | Odoo 19 | Community / Enterprise compatibility to be validated | [applications/odoo/ai_odoo19](applications/odoo/ai_odoo19/) |
| **AI App Odoo 20** | Odoo 20 | Community implementation; Enterprise compatibility to be validated | [applications/odoo/ai_odoo20](applications/odoo/ai_odoo20/) |
| **AI App ERPNext v15** | ERPNext 15 | Frappe Framework 15 | [applications/erpnext/ai_erpnext15](applications/erpnext/ai_erpnext15/) |
| **AI App ERPNext v16** | ERPNext 16 | Frappe Framework 16 | [applications/erpnext/ai_erpnext16](applications/erpnext/ai_erpnext16/) |

## Shared product direction

The four applications are intended to provide a consistent AI assistant experience while using native framework integrations:

- AI provider configuration and connection testing.
- Floating assistant available from ERP screens.
- Current screen and document context.
- Permission-aware business record retrieval.
- Knowledge assistant and retrieval-augmented generation (RAG).
- Model Context Protocol (MCP) integration.
- Guardrails, audit events, and evaluation workflows.

**Important:** Shared direction does not mean feature parity is already complete. See [PRODUCT-STATUS.md](PRODUCT-STATUS.md) and each application's README for implemented behavior and known gaps.

## Installation model

Each application is installed into an existing compatible ERP environment. It does not replace the ERP platform, database, authentication, accounting, inventory, or business workflows. Provider infrastructure (for example, an Ollama server and model) is deployed and managed separately unless a future installer explicitly documents otherwise.

## Compatibility policy

- Install only the adapter matching the ERP major version.
- Verify the exact ERP/framework release and dependencies before deployment.
- Test installation, upgrade, uninstall, permissions, and provider failures on a disposable environment.
- Treat alpha and beta versions as development software, not production-certified releases.
