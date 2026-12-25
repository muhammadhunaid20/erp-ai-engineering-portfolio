# AI ERP Engineering Portfolio

A hands-on engineering portfolio for native AI extensions to Odoo and ERPNext. The goal is to connect real ERP workflows with AI capabilities while preserving ERP authorization, deterministic business rules and human oversight.

## Featured working evidence

### AI Odoo 20 — development beta

[Application source](applications/odoo/ai_odoo20/) · [Setup guide](applications/odoo/ai_odoo20/README.md)

The strongest current ERP application demonstration. The Odoo 20 test environment has exercised the administrator provider setup, Ollama/OpenAI/Anthropic adapters, a real inference connection test and the chatbot integration. The addon is a development beta, not production-certified. See the application README for prerequisites, security caveats and known limitations.

### AI Odoo 20 Payroll — application foundation

[Application source](applications/odoo/ai_odoo20_payroll/) · [Setup and workflow guide](applications/odoo/ai_odoo20_payroll/README.md)

An independent Odoo 20 Community payroll foundation covering salary categories and rules, structures, employment agreements, payroll runs, payslip generation and review/approval workflows. Accounting posting, statutory localization, attendance integrations and production certification are not included in the current foundation.

### AI Payroll Verification Agent — working prototype

[Separate project repository](https://github.com/muhammadhunaid20/ai-payroll-verification-agent)

A Python and OpenRouter-powered prototype integrating Google Sheets for payroll validation, discrepancy identification and human-reviewed corrections. It is separate from the Odoo payroll addon.

## AI ERP product family

Four native, version-specific ERP applications are maintained in this repository. They are at different maturity levels; they should not be presented as equally complete.

| Product | Current status | Evidence / next validation |
|---|---|---|
| **AI Odoo 20** | <strong>Development beta</strong> | Provider setup, real inference test and chatbot exercised in an Odoo 20 test environment. Broader permission, multi-company and production validation remain. |
| **AI ERPNext 16** | Alpha | App foundation and local Ollama chat tested; clean-install, upgrade and full permission coverage remain. |
| **AI ERPNext 15** | Alpha | App/API foundation and basic checks documented; live model validation and broader permission testing remain. |
| **AI Odoo 19** | Alpha | Addon/workspace foundation with static checks; runtime chatbot and provider inference are not established. |

See [PRODUCT-STATUS.md](PRODUCT-STATUS.md) for the detailed implementation boundaries and release gates, and [PRODUCTS.md](PRODUCTS.md) for the product catalogue.

## Architecture at a glance

```mermaid
flowchart LR
    U[Authenticated ERP user] --> UI[Native ERP assistant UI]
    UI --> AD[Version-specific ERP adapter]
    AD --> AUTH[ERP-native authorization and record rules]
    AUTH --> CTX[Allowlisted business context]
    CTX --> AI[Provider / agent orchestration]
    AI --> LLM[Configured LLM provider]
    AI -. future capability .-> RAG[RAG and pgvector]
    AI -. future capability .-> MCP[Controlled MCP tools]
    AI --> RESP[Evidence-based response]
    RESP --> U
    AI --> HUMAN[Human approval for consequential actions]
    HUMAN --> ERP[ERP workflow / authorized operation]
```

The diagram is a target interaction model, not a claim that every component is implemented. RAG, pgvector and MCP remain roadmap capabilities unless a product's status document explicitly confirms implementation and testing. ERP-native authorization must be enforced before any business data is exposed to an AI provider.

## Technology and engineering areas

- **ERP:** Odoo, ERPNext, Frappe
- **Programming and integration:** Python, SQL, REST APIs
- **AI:** LLM integrations, assistants, tool calling, RAG, embeddings, vector search, MCP
- **Data and infrastructure:** PostgreSQL, pgvector (planned integration), Docker, Linux, Git and GitHub
- **Enterprise controls:** RBAC, permission-aware retrieval, guardrails, human-in-the-loop workflows, evaluation and auditability

## Engineering principles

1. Extend existing ERP platforms through native application mechanisms.
2. Treat ERP authentication, record rules and company boundaries as authoritative.
3. Use deterministic logic for financial and operational calculations.
4. Keep consequential writes behind explicit authorization and human approval.
5. Test installation, upgrades, provider failures and access boundaries before release.
6. Distinguish implemented, tested, prototype, in-progress and planned capabilities.
7. Use synthetic data in public demonstrations; never commit credentials or confidential records.

## Repository map

- `applications/odoo/` — AI Odoo 19, AI Odoo 20 and AI Odoo 20 Payroll.
- `applications/erpnext/` — AI ERPNext 15 and AI ERPNext 16.
- `docs/architecture/` — architecture and engineering design.
- `tests/` — Python contract, provider-adapter and smoke tests.
- `.github/workflows/` — continuous integration checks.
- `deployment/` — local development deployment configuration.

## Getting started

Choose the exact ERP version and read its application README before installation. For AI Odoo 20, start with [the installation and provider configuration guide](applications/odoo/ai_odoo20/README.md). Use a disposable test database, a least-privilege test user and synthetic records. Do not install alpha/beta software in production.

Run the repository's current automated checks from the repository root:

```bash
python3 -m pip install pytest
python3 -m pytest -q tests
```

These tests are not a substitute for running the addon inside each supported ERP version. Container and ERP runtime checks must be performed separately.

## Validation and roadmap

- [Product status and release gates](PRODUCT-STATUS.md)
- [Architecture design](docs/architecture/SCALABLE-ERP-AI-PLATFORM.md)
- [Engineering validation strategy](docs/ENGINEERING-VALIDATION.md)

The roadmap includes permission-aware document ingestion, RAG, embeddings, pgvector retrieval, MCP integrations, broader ERP-specific security tests, evaluations, audit trails and operational monitoring. Each item will be marked implemented only when code and repeatable test evidence exist.

---

**Portfolio:** [github.com/muhammadhunaid20](https://github.com/muhammadhunaid20) · **LinkedIn:** [linkedin.com/in/muhammadhunaid](https://www.linkedin.com/in/muhammadhunaid/)
