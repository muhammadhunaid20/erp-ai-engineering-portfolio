# Technical Overview

This guide provides a structured walkthrough of the four-product ERP and AI engineering portfolio, its architecture, implementation boundaries and current validation status.

## Architecture at a glance

The repository is organized into four reusable engineering products:

1. **AI ERP Application** — native adapters for ERPNext 15/16 and Odoo 19/20.
2. **Enterprise AI Intelligence Platform** — shared agents, retrieval-augmented generation, pgvector, evaluations, guardrails and audit capabilities.
3. **ERP Integration & MCP Platform** — ERP adapters, REST interfaces, controlled MCP tools, authorization and project context.
4. **Data Engineering & BI Platform** — SQL, Python, ETL/ELT, data quality, reconciliation datasets and analytics architecture.

## Recommended technical review path

| Step | Documentation | Focus |
|---|---|---|
| 1 | [AI ERP Application](../products/ai-erp-application/README.md) | Product boundaries and four platform adapters |
| 2 | [Adapter contract](../products/ai-erp-application/ADAPTER-CONTRACT.md) | Platform-specific integration behavior |
| 3 | [Finance reconciliation case study](case-studies/finance-reconciliation.md) | Deterministic controls and evidence-based analysis |
| 4 | [Product catalogue](../PRODUCTS.md) | Scope, package boundaries and maturity |
| 5 | [Architecture portfolio](../PORTFOLIO.md) | Isolation, security and deployment principles |

## Flagship application

The AI ERP Application is one reusable product distributed through four native adapters:

- ERPNext 15
- ERPNext 16
- Odoo 19 Community / Enterprise
- Odoo 20 Community / Enterprise

The other products provide shared AI intelligence, ERP integration/MCP and data engineering/BI capabilities. Their implementation status is documented separately.

## Engineering capabilities

- ERP process modeling, requirements analysis, fit-gap, configuration, UAT and migration.
- Python, SQL, PostgreSQL and REST integration.
- ERPNext/Frappe and Odoo application architecture.
- LLM provider integration, RAG, embeddings, pgvector and MCP foundations.
- Permission-aware design, deterministic reconciliation and auditability.
- Docker-based development, automated checks and GitHub Actions.

## Validation principles

Evaluate each capability using reproducible evidence:

- Can the application install on a clean supported ERP version?
- Do automated tests and runtime checks pass?
- Are permissions enforced for non-administrator roles?
- Are calculations deterministic and traceable to source records?
- Are AI explanations grounded in retrieved evidence?
- Are limitations and remaining implementation work documented?

A package build or syntax check alone does not establish clean installation, upgrade safety, permission correctness, production readiness or scale.

## Project data and integrity

All demonstrations are simulated engineering exercises using synthetic data. No employer-owned code, confidential information, production credentials or confidential business records are included. Implemented, tested, prototype and planned capabilities are explicitly distinguished.
