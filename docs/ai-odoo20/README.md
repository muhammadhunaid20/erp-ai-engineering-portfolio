# AI Odoo 20 — engineering guide

An assistant inside the Odoo 20 Community backend. It answers from records the signed-in
user may already read and from approved documents, and it checks every answer against that
evidence before showing it. It is a development beta, not a certified production system.

**New here?** Read [Architecture](ARCHITECTURE.md) (10 minutes), then the
[demonstration guide](../AI-ODOO20-RECRUITER-DEMO.md).

| Topic | Document |
|---|---|
| Overview, system diagram, request lifecycle | [Architecture](ARCHITECTURE.md) |
| Sign-in, authorization, Odoo ORM boundaries | [Security](SECURITY.md#who-may-see-what) |
| Prompt injection and output validation | [Security](SECURITY.md#prompt-injection) |
| Document ingestion, chunking, embeddings, retrieval | [RAG and MCP](RAG-AND-MCP.md) |
| MCP service and tool restrictions | [RAG and MCP](RAG-AND-MCP.md#mcp-service) |
| Tests, evaluation, and defects they found | [Testing](TESTING.md) |
| Decisions, trade-offs and known limitations | [Decisions](DECISIONS.md) |
| Installation and reproducible setup | [Deployment](../../deployment/README.md), [portability](../PORTABILITY-AND-REPRODUCIBILITY.md) |
| Backup, restore, upgrade, credentials | [Operations runbook](../OPERATIONS-RUNBOOK.md) |
| What is proven, and by which run | [Evidence](../milestone-1-evidence.md), [traceability](../milestone-1/TRACEABILITY.md) |

The documents in `docs/architecture/` describe a wider target platform, not this product.
