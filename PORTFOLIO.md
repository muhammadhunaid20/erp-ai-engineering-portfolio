# Four-Product Engineering Portfolio

This repository organizes its work into four reusable engineering products. The products share standards and integration contracts but can be developed, deployed and evaluated independently.

## Product 1 — AI ERP Application

A reusable AI application delivered through four native ERP adapters:

| Adapter | Platform |
|---|---|
| ERPNext 15 | Frappe / ERPNext 15 |
| ERPNext 16 | Frappe / ERPNext 16 |
| Odoo 19 | Community / Enterprise |
| Odoo 20 | Community / Enterprise |

The adapters provide native ERP integration while targeting common AI capabilities. See the [product architecture](products/ai-erp-application/README.md) and [adapter contract](products/ai-erp-application/ADAPTER-CONTRACT.md).

## Product 2 — Enterprise AI Intelligence Platform

Shared intelligence services for ERP and business workflows:

- Specialist agents for Finance, Inventory, Procurement, Audit and Operations.
- RAG, embeddings, pgvector and knowledge retrieval.
- Deterministic reconciliation and discrepancy analysis.
- Evaluation datasets, quality checks and regression testing.
- Guardrails, human approvals, RBAC and audit events.

**Status:** architecture and component prototypes; shared-core extraction and end-to-end qualification remain in progress.

## Product 3 — ERP Integration & MCP Platform

Controlled integration between ERP applications, shared services and AI clients:

- ERP-specific adapters for Odoo and ERPNext.
- REST APIs and service contracts.
- MCP server and allowlisted read-only tools.
- Identity, authorization and project-context enforcement.
- Request tracing, auditability and failure handling.

**Status:** MCP foundation and integration prototypes; complete cross-platform security and operational validation remain in progress.

## Product 4 — Data Engineering & BI Platform

Data processing and analytics capabilities for operational and management reporting:

- SQL and Python data processing.
- ETL/ELT design and data quality controls.
- Reconciliation datasets and evidence lineage.
- Snowflake, dbt and Power BI learning and integration roadmap.
- Governed reporting across independently authorized projects.

**Status:** architecture and roadmap; production-grade pipelines and BI deliverables are planned work.

## Demonstration scenarios

1. Trial Balance versus Stock Valuation reconciliation.
2. Evidence-based finance discrepancy investigation.
3. Queue backlog, dormant jobs and worker-health monitoring.
4. Inventory and warehouse intelligence.
5. Procurement controls and operational analytics.
6. Role-aware AI assistance and controlled actions.

## Multi-project architecture

- Reusable products deployed to independently configured projects.
- Separate credentials, databases and retrieval boundaries where required.
- Development, test, staging and production environments.
- Independent upgrades, backups, monitoring and rollback.
- Shared services scaled according to workload, isolation and recovery requirements.

**Architectural target:** support 1,000+ independently configured ERP and AI projects. This is a design objective, not a measured or production-certified capacity claim.

## Engineering principles

1. Extend ERP platforms through supported mechanisms; do not modify standard core code.
2. Enforce native ERP permissions before data reaches AI services.
3. Use deterministic business rules for financial calculations.
4. Keep read-only behavior as the default; require approval for sensitive writes.
5. Maintain evidence, evaluation results and audit trails.
6. Separate implemented, tested, prototype and planned capabilities.

## Technology

Python | PostgreSQL | pgvector | SQL | Odoo | ERPNext | Frappe | REST APIs | MCP | RAG | Docker | GitHub Actions | Snowflake | dbt | Power BI

## Portfolio disclaimer

All projects are simulated engineering exercises using synthetic data. No employer-owned code, confidential information or credentials are used.
