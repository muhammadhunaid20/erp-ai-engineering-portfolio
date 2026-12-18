# Technology Decisions

| Capability | Decision |
|---|---|
| ERP applications | Native implementation per ERP |
| AI agents | Shared reusable framework |
| ERP adapters | Separate per platform |
| REST APIs | ERP connectivity |
| MCP | Controlled AI tool interface |
| RAG | Shared retrieval framework |
| pgvector | Shared infrastructure with project isolation |
| RBAC | Shared framework with ERP-aware enforcement |
| Guardrails | Shared policy engine |
| Evaluations | Shared framework and separate test datasets |
| Infrastructure | Independent deployment configurations |
| BI | Shared data engineering patterns |

Shared does not mean unrestricted cross-project access.
Authorization must be enforced before retrieval and tool execution.
