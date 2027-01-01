# AI & Enterprise Engineering Portfolio

A practical engineering portfolio demonstrating the design, development, integration, deployment, and operation of AI-enabled enterprise applications and supporting platforms.

## Engineering Domains

| Domain | Scope |
|---|---|
| AI Applications & Enterprise Software | ERP adapters, AI assistants, business applications and reusable components |
| AI Platform Engineering | LLM providers, RAG, embeddings, vector databases, MCP, agents and evaluations |
| Platform & DevOps Engineering | Docker, CI/CD, automation, testing and release management |
| Infrastructure & Cloud Engineering | Linux, networking, databases, containers, cloud and infrastructure automation |
| Security & Reliability Engineering | RBAC, access control, guardrails, audit, monitoring, backup and recovery |

## AI ERP Adapters

- **AI ERPNext 15**
- **AI ERPNext 16**
- **AI Odoo 19**
- **AI Odoo 20**

These are version-specific addons for an already-installed and supported ERP environment. This repository does **not** distribute ERP platform source code, install a standard ERP for you, replace an existing ERP, or migrate your ERP database.

Install only the adapter matching the major version of your existing ERP. The ERP platform, database, authentication, accounting, inventory and business workflows remain under the existing installation's control.

## Repository Structure

```text
applications/          Enterprise applications and ERP adapters
ai-platform/           Shared AI capabilities and services
platform-devops/       CI/CD, Docker and automation
infrastructure-cloud/  Infrastructure and deployment foundations
security-reliability/  Security, monitoring and reliability
deployment/            Optional shared AI-service deployment
tests/                 Automated repository tests
scripts/               Setup, diagnostics and validation
docs/                  Architecture, installation and operations guides
.github/workflows/     GitHub automation
```

## Portability model

- ERP adapters are installed into existing ERP environments; no standard ERP stack is bundled as a prerequisite.
- Shared AI services are independently deployable and reusable.
- Configuration is externalized through documented environment variables and site settings.
- Secrets, database contents, filestores and model weights are not committed to Git.
- Each ERP major version has its own compatibility and installation instructions.
- Automated checks validate repository contracts; runtime compatibility must additionally be tested against the exact ERP release.

## Getting Started

1. Review the relevant adapter README under `applications/`.
2. Confirm the exact ERP major version and its supported framework/runtime version.
3. Install the adapter into the existing ERP's addon/app path using the documented method.
4. Configure an AI provider reachable from the ERP backend.
5. Deploy shared AI services only if your chosen features require them.
6. Run the repository validation and adapter-specific tests before production use.

For repository setup and validation, see [Portability and Reproducibility](docs/PORTABILITY-AND-REPRODUCIBILITY.md). For a concise product walkthrough and verified scope, see the [AI Odoo 20 demonstration guide](docs/AI-ODOO20-RECRUITER-DEMO.md). Its architecture, security and testing are explained in the [engineering guide](docs/ai-odoo20/README.md).

## Status

This portfolio is an evolving engineering workspace. Components have different implementation and testing maturity. Refer to [PRODUCT-STATUS.md](PRODUCT-STATUS.md) and each component's README for verified behavior and known gaps. No component should be considered production-certified solely because CI passes.

## License

See individual application and component directories for their applicable licenses.
