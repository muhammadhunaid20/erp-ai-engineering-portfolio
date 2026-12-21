# ERP & AI Engineering Portfolio

**A practical engineering portfolio spanning enterprise ERP applications, applied AI, integrations and data engineering.**

This repository explores how complex business workflows can be translated into reusable software: native ERP applications, controlled AI assistance, integration services and data/BI capabilities. Demonstrations use simulated projects and synthetic data.

## Engineering focus

The work combines ERP implementation and business-process knowledge across finance, procurement, inventory, warehousing, manufacturing, sales, CRM, fixed assets and HR/payroll with hands-on application engineering and AI integration.

The technical direction is **ERP & AI Engineering**, supported by integration, automation and data/BI capabilities.

## Four engineering products

| Product | Scope | Current maturity |
|---|---|---|
| **1. AI ERP Application** | Native adapters for ERPNext 15/16 and Odoo 19/20 | Four adapter codebases; ERPNext local test history documented; Odoo live validation pending |
| **2. Enterprise AI Intelligence Platform** | Shared agents, RAG, pgvector, evaluations, guardrails and audit | Architecture and component prototypes |
| **3. ERP Integration & MCP Platform** | REST integrations, controlled MCP tools, authorization and project context | MCP foundation and integration prototypes |
| **4. Data Engineering & BI Platform** | SQL, Python, ETL/ELT, data quality and BI architecture | Architecture and roadmap |

## Flagship: AI ERP Application

One reusable product delivered through four independently installable native adapters:

- ERPNext 15
- ERPNext 16
- Odoo 19 Community / Enterprise
- Odoo 20 Community / Enterprise

The application is designed to extend ERP platforms through supported mechanisms, preserve native permissions and keep project configuration separate. See the [application architecture](products/ai-erp-application/README.md), [adapter contract](products/ai-erp-application/ADAPTER-CONTRACT.md) and [product catalogue](PRODUCTS.md).

## Engineering scenarios

- Trial Balance versus Stock Valuation reconciliation.
- Evidence-based investigation of finance discrepancies.
- Background queue backlogs, dormant jobs and worker-health monitoring.
- Inventory, procurement and warehouse intelligence.
- Role-aware AI assistance with controlled access.

**Engineering principle:** financial calculations and reconciliations use deterministic business logic. AI helps explain evidence and investigate exceptions; it does not invent accounting results or bypass ERP permissions.

## Technical stack

**ERP:** Odoo, ERPNext, Frappe  
**Languages & data:** Python, SQL, PostgreSQL  
**AI:** LLM integration, agents, RAG, embeddings, pgvector, MCP, evaluations and guardrails  
**Integration & infrastructure:** REST APIs, Docker, Linux, Git, GitHub Actions  
**Analytics:** Power BI, DAX, Power Query; dbt and Snowflake roadmap

## Start with the technical overview

- [Technical Overview](docs/TECHNICAL-OVERVIEW.md)
- [Finance and inventory reconciliation case study](docs/case-studies/finance-reconciliation.md)

## Explore the architecture

- [Four-product portfolio](PORTFOLIO.md)
- [Product catalogue and maturity](PRODUCTS.md)
- [AI ERP Application](products/ai-erp-application/README.md)
- [Adapter contract](products/ai-erp-application/ADAPTER-CONTRACT.md)
- [Scalable ERP & AI architecture](docs/architecture/SCALABLE-ERP-AI-PLATFORM.md)

## Verification and transparency

This is an evolving engineering portfolio, not a claim that every planned capability is production-ready. Product 1 contains four native adapter codebases; ERPNext has documented local test history, while Odoo 19/20 still require live installation and feature validation. The current ERPNext 15 AI experience is also being rechecked in the local runtime.

Products 2–4 represent architecture, foundations and prototypes at differing levels of maturity. Each capability must be evaluated against its own tests and runtime evidence. A successful syntax check or package build alone does not prove clean installation, upgrade safety, security or production readiness.

The 1,000+ project figure is an architectural design target, not a measured capacity or production deployment claim.

## Connect

- [LinkedIn](https://www.linkedin.com/in/muhammadhunaid/)
- [GitHub profile](https://github.com/muhammadhunaid20)

## Project data and integrity

All projects are simulated engineering exercises using synthetic data. No employer-owned code, confidential information, production credentials or confidential business records are included.
