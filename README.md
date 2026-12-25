# AI & Enterprise Engineering Portfolio

A practical engineering portfolio demonstrating the design, development, integration, deployment, and operation of AI-enabled enterprise applications and supporting platforms.

## Engineering Domains

| Domain | Scope |
|---|---|
| AI Applications & Enterprise Software | ERP integrations, AI assistants, business applications and reusable components |
| AI Platform Engineering | LLM providers, RAG, embeddings, vector databases, MCP, agents and evaluations |
| Platform & DevOps Engineering | Docker, CI/CD, automation, testing and release management |
| Infrastructure & Cloud Engineering | Linux, networking, databases, containers, cloud and infrastructure automation |
| Security & Reliability Engineering | RBAC, access control, guardrails, audit, monitoring, backup and recovery |

## Applications

The AI ERP application family currently includes:

- **AI ERPNext 15**
- **AI ERPNext 16**
- **AI Odoo 19**
- **AI Odoo 20**

These are version-specific integrations for existing ERP installations. They are not replacements for the underlying ERP platforms.

Additional applications and reusable components are maintained under `applications/`.

## Repository Structure

```text
applications/          Enterprise applications and ERP integrations
ai-platform/           Shared AI capabilities and services
platform-devops/       CI/CD, Docker and automation
infrastructure-cloud/  Infrastructure and deployment foundations
security-reliability/  Security, monitoring and reliability
deployment/            Deployment configurations and templates
tests/                 Automated and compatibility tests
scripts/               Setup, diagnostics and maintenance scripts
docs/                  Architecture, installation and operations guides
.github/workflows/     GitHub automation
## Engineering Principles

- Portable and reproducible deployments.
- Reusable components instead of unnecessary duplication.
- Compatibility with existing enterprise platforms.
- Explicit configuration and environment-based secrets.
- Least-privilege access and permission-aware AI operations.
- Automated testing and documented operational procedures.

## Getting Started

1. Review application-specific README files under `applications/`.
2. Review deployment instructions under `deployment/`.
3. Use `.env.example` files as configuration templates.
4. Keep credentials and private environment files out of version control.
5. Follow documented setup and testing procedures.

## Documentation

See `docs/` for architecture, installation, deployment, security and operations documentation.

## Status

This portfolio is an evolving engineering workspace. Components may have different implementation and testing maturity. Refer to their documentation and test results before production use.

## License

See individual application and component directories for their applicable licenses.
