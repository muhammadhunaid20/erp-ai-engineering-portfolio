# AI ERP Application

One reusable AI application with four independently installable ERP adapters.

## Supported packages

| Package | Existing native application | Target platform |
|---|---|---|
| ERPNext 15 adapter | `applications/erpnext/ai_erpnext15` | Frappe / ERPNext 15 |
| ERPNext 16 adapter | `applications/erpnext/ai_erpnext16` | Frappe / ERPNext 16 |
| Odoo 19 adapter | `applications/odoo/ai_odoo19` | Odoo 19 Community / Enterprise |
| Odoo 20 adapter | `applications/odoo/ai_odoo20` | Odoo 20 Community / Enterprise |

The current source folders are retained as compatibility adapters during the
unification. They are not yet a single shared runtime. Shared domain services
must be extracted behind stable interfaces before duplicated business logic is
removed.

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

## Current verified scope

The repository contains four native application prototypes and a basic CI
workflow. The existing ERPNext 15 README reports alpha status; ERPNext 16 and
Odoo adapter READMEs/manifests describe their current prototype scope.
A successful package build does not prove installation or live AI operation.
Track platform-specific clean-install, permission, provider and reconciliation
tests before marking any adapter production-ready.
