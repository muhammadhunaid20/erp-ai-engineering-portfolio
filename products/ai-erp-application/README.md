# AI ERP Application

One reusable AI application with four independently installable ERP adapters.

## Supported packages

| Package | Existing native application | Target platform |
|---|---|---|
| ERPNext 15 adapter | `applications/erpnext/ai_erpnext15` | Frappe / ERPNext 15 |
| ERPNext 16 adapter | `applications/erpnext/ai_erpnext16` | Frappe / ERPNext 16 |
| Odoo 19 adapter | `applications/odoo/ai_odoo19` | Odoo 19 Community / Enterprise |
| Odoo 20 adapter | `applications/odoo/ai_odoo20` | Odoo 20 Community / Enterprise |

Each package is a version-specific adapter for the same AI ERP Application:
the products share one name, adapter contract, security expectations and
release workflow. The current native packages do not yet load one shared runtime
library; common provider and domain code remains duplicated in some adapters.
The adapter contract defines the boundary for later shared-core extraction.

## Target architecture

- **Shared core:** provider abstraction, AI orchestration, reconciliation domain
  rules, policy enforcement, audit events and evaluation contracts.
- **ERP adapters:** native UI, lifecycle hooks, authentication, permission
  checks, ERP data access and package-specific migrations.
- **Project configuration:** provider endpoint/model, feature flags, role
  mapping and project-specific settings. Secrets stay outside source control.
- **Optional AI services:** independently deployed API, worker, RAG and vector
  storage. An existing ERP installation must not need to replace its database
  or standard ERP source code.

## Safety rules

1. Extend ERPNext/Frappe and Odoo through supported app/module mechanisms.
2. Enforce ERP permissions before any business data reaches an AI provider.
3. Keep financial calculations deterministic and read-only by default.
4. Never execute AI-generated SQL or ERP mutations.
5. Require explicit approval for future write operations.
6. Isolate project configuration, credentials, retrieval and audit records.
7. Upgrade with backups, migrations, compatibility checks and rollback steps.

## Build packages

The workflow `.github/workflows/build-ai-erp-packages.yml` creates four ZIP
artifacts from the existing native adapter directories. Push a tag matching
`ai-erp-v*` to publish a GitHub Release with those artifacts.

These ZIPs are version-specific native app source packages, not standalone ERP
installers and not a claim of production certification. Install them into a
compatible test ERP first.

## Current verified scope (2026-12-21)

- ERPNext 15 and ERPNext 16 live sites have the corresponding 0.1.0 adapter
  installed. Their authenticated chat APIs returned local Ollama responses and
  their read-only Demo company stock/GL reconciliations returned `MATCH`.
- The ERPNext 16 frontend site name is `frontend`; the configured host works,
  while `localhost:8080` needs a matching site host configuration.
- The ERPNext 16 runtime image has no Node executable. Its static app link was
  installed in the live frontend container, but a normal image rebuild must
  package built app assets because backend-local links are not shared to the
  frontend container.
- Odoo 19 and Odoo 20 have automated provider, manifest, ACL and owner-rule
  checks, but no live Odoo runtime was available for installation testing.
- Automated checks do not establish clean installation, upgrade/uninstall,
  non-admin permissions or production readiness across all four platforms.
