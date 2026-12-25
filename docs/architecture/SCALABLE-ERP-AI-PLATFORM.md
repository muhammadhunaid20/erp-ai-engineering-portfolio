# Scalable ERP & AI Engineering Architecture

## 1. Architecture Overview

The platform uses a hybrid architecture:

- ERP-specific native applications.
- Shared AI intelligence and infrastructure services.
- ERP-specific integration adapters.
- Independent project configurations and deployments.
- Centralized engineering standards and governance.

The target is to support 1,000+ projects through reusable products and independently managed deployments. Actual capacity requires load testing and operational validation.

## 2. ERP Application Layer

### Odoo
Native Odoo addons using models, views, manifests, security rules, ORM, APIs and migrations.

### ERPNext
Native Frappe applications using DocTypes, hooks, permissions, APIs and migrations.

### Dynamics 365
Future integrations using supported APIs and product-specific extension mechanisms. Finance & Operations, Business Central and Dataverse must be treated as distinct platforms.

Business capabilities may share specifications and rules, but application implementations remain platform-native.

## 3. Shared AI Platform

- Agent orchestration and specialist agents.
- Business rules and deterministic discrepancy engines.
- RAG and knowledge retrieval.
- Embedding generation and vector search.
- pgvector-backed knowledge storage.
- Evaluation datasets and automated testing.
- Guardrails, approvals and policy enforcement.
- Audit logging and observability.

Specialist agents include Finance, Inventory, Procurement, Audit and Operations.

## 4. ERP Integration Layer

Each ERP adapter translates shared business capabilities into platform-specific operations.

REST APIs are the primary integration mechanism. MCP exposes controlled tools to AI agents and compatible AI clients; it does not replace ERP APIs, authentication or authorization.

Example flow:

AI Agent -> MCP Tool -> Authorization Check -> ERP Adapter -> ERP API -> Evidence -> Agent Response.

## 5. Security and RBAC

- Authenticate the user and establish trusted identity.
- Resolve project, organization, company and ERP context.
- Enforce role and record-level permissions.
- Apply least-privilege access.
- Re-check authorization before every sensitive action.
- Isolate project data, credentials and vector retrieval.
- Record requests, evidence, approvals and execution outcomes.

The shared authorization framework must respect each ERP's authoritative permissions.

## 6. RAG and pgvector

RAG retrieves approved policies, documentation and business knowledge.

pgvector provides embedding storage and similarity search in PostgreSQL. Project-level isolation and access filtering are mandatory.

Financial balances, stock quantities and accounting calculations must come from authoritative ERP records and deterministic queries, not semantic similarity.

## 7. Guardrails and Human Approval

- Read-only operations by default.
- Explicit policies for write operations.
- Human approval for sensitive financial or inventory changes.
- Closed-period protection.
- Tool allowlists and execution limits.
- Idempotency, auditability and post-action verification.

## 8. Evaluation Framework

Evaluate:
- Business calculation accuracy.
- Root-cause evidence quality.
- Retrieval relevance.
- Permission enforcement.
- Hallucination and unsafe-action rates.
- Tool reliability.
- Cross-project isolation.
- Regression and compatibility.

Use separate test datasets and scenarios for each ERP and project.

## 9. Finance Reconciliation Demonstration

Compare Trial Balance inventory balances with stock valuation for the same company, accounting date, accounts, currency and reporting scope.

Investigate possible causes such as unposted valuation entries, account mapping, backdated transactions, manual journals, landed costs and valuation configuration.

Provide evidence, explain the difference and recommend corrections. Closed-period changes require authorized finance review and formal accounting policy.

## 10. Queue and Worker Monitoring

Monitor pending job age, worker health, queue subscriptions, failed jobs, scheduler status, locks and infrastructure connectivity.

Use bounded operational automation with health checks, retry controls, idempotency and audit logging. AI must not independently restart services or repost financial entries without controlled authorization.

## 11. Infrastructure and Deployment

- Docker-based development and deployment.
- Independent project configurations and secrets.
- PostgreSQL and pgvector.
- CI/CD, tests and versioned releases.
- Monitoring, logging, backup and recovery.
- Kubernetes-ready deployment design for future scale.
- Independent upgrades and rollback procedures.

## 12. Data Engineering and BI

Python, SQL, ETL/ELT, Snowflake, dbt and Power BI provide data integration, transformation, analytics and reporting.

Cross-project analytics must follow explicit data governance and authorization.

## 13. Scalability Strategy

Do not assume one server or one database per project is mandatory. Choose shared or dedicated infrastructure based on isolation, workload, compliance, performance and recovery requirements.

Scale stateless services horizontally where appropriate. Partition workloads, monitor resource utilization, test concurrency and validate recovery.

## 14. Implementation Status

This document defines the target architecture. Each capability must be tracked as planned, in development, prototype or implemented and tested. No production readiness or 1,000-project capacity is claimed without evidence.


## 15. Request and authorization flow (target design)

The following diagram separates the currently exercised Odoo 20 provider/chat path from roadmap components. Dashed connections represent planned integrations, not shipped functionality.

```mermaid
flowchart TD
    USER[Authenticated ERP user] --> UI[Native ERP assistant UI]
    UI --> ADAPTER[Odoo / Frappe version adapter]
    ADAPTER --> AUTH[ERP-native identity and authorization]
    AUTH --> SCOPE[Allowlisted models, fields and records]
    SCOPE --> CONTEXT[Bounded ERP context]
    CONTEXT --> ORCH[AI provider / orchestration layer]
    ORCH --> PROVIDER[Configured LLM provider]
    ORCH -. planned .-> RETRIEVAL[Document ingestion and RAG]
    RETRIEVAL -. planned .-> VECTOR[(PostgreSQL + pgvector)]
    ORCH -. planned .-> TOOLS[Allowlisted MCP tools]
    PROVIDER --> ANSWER[Response with source context]
    ANSWER --> UI
    ORCH --> REVIEW[Human review and approval]
    REVIEW --> WRITE[Authorized ERP workflow]
```

### Security boundaries

- Authenticate the user in the ERP before building context.
- Apply native model, record, field and company restrictions before sending context to an external provider.
- Do not use elevated ORM access to bypass the user's permissions for assistant retrieval.
- Keep provider credentials server-side and restrict configuration to administrators.
- Treat retrieved documents and model output as untrusted input.
- Do not permit arbitrary SQL, Python, shell or unrestricted ERP method execution.
- Require explicit authorization, confirmation and audit evidence for consequential write operations.

### Validation status

This is a reference design. The product-specific status matrix is authoritative for what exists today. Do not infer that a diagrammed component has been implemented merely because it appears in the architecture.
