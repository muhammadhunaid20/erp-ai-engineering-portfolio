# Product Catalogue

The portfolio is organized into four reusable engineering products. Product 1 currently has four native ERP adapter packages. Products 2–4 describe shared platform capabilities and their implementation roadmaps.

## Product 1 — AI ERP Application

One reusable AI application distributed through four independently installable ERP adapters.

| Package | Supported ERP | Edition |
|---|---|---|
| AI ERP Application — ERPNext 15 adapter | ERPNext 15 | Frappe |
| AI ERP Application — ERPNext 16 adapter | ERPNext 16 | Frappe |
| AI ERP Application — Odoo 19 adapter | Odoo 19 | Community / Enterprise |
| AI ERP Application — Odoo 20 adapter | Odoo 20 | Community / Enterprise |

The four packages share one product identity and target shared AI services while preserving native ERP integration, permissions, lifecycle hooks and migrations.

**Current maturity:** ERPNext 15/16 have documented local installation and API checks. Odoo 19/20 have automated provider, manifest, ACL and owner-rule checks, but still require live runtime installation and feature validation.

See [AI ERP Application architecture and packaging](products/ai-erp-application/README.md).

## Product 2 — Enterprise AI Intelligence Platform

Shared AI services for specialist agents, RAG, pgvector, deterministic business analysis, evaluations, guardrails, RBAC and audit.

**Current maturity:** architecture and component prototypes; shared-core extraction and end-to-end qualification remain in progress.

## Product 3 — ERP Integration & MCP Platform

ERP adapters, REST APIs, controlled MCP tools, identity and authorization enforcement, project context and auditability.

**Current maturity:** MCP foundation and integration prototypes; full cross-platform security and operational validation remain in progress.

## Product 4 — Data Engineering & BI Platform

SQL, Python, ETL/ELT, data quality, reconciliation datasets, evidence lineage and BI integrations including Snowflake, dbt and Power BI.

**Current maturity:** architecture and roadmap; production-grade pipelines and BI deliverables remain planned work.

## Product qualification

These products are an evolving engineering portfolio. A package build or syntax test does not prove clean installation, upgrade safety, permission correctness, production readiness or scale. Each capability must be validated on its target platform and tracked as planned, prototype, implemented or tested.
