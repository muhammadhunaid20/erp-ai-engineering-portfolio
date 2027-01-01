# AI ERP engineering implementation playbook

This playbook records executable foundations and the remaining production gates.
Do not label a capability production-ready until its runtime tests pass.

## 1. RAG: document ingestion and pgvector

The first supported ingestion formats are UTF-8 Markdown and text. The pipeline
normalizes and chunks content, obtains embeddings from Ollama's `/api/embed`,
and stores source, SHA-256, chunk index, project, company and metadata alongside
the vector. Default embedding model: `nomic-embed-text` (768 dimensions).

1. Start the existing PostgreSQL/pgvector and Ollama services.
2. Pull the embedding model: `docker compose -f deployment/ai-services.compose.yaml exec ollama ollama pull nomic-embed-text`.
3. Apply `ai-platform/mcp/migrations/001_knowledge_and_audit.sql` to the dedicated AI database.
4. Set `OLLAMA_URL`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS=768` and PostgreSQL credentials.
5. Call `ingest_file(conn, project_key=..., path=..., company_id=...)`.
6. Call `search_knowledge(conn, project_key=..., query=..., company_id=...)`.

Retrieval always requires a project key and returns shared or matching-company
chunks. The migration provisions a dedicated NOLOGIN RAG table owner, forces
project/company RLS, and grants Odoo read-only access through a separate
non-superuser runtime login. The MCP login is also separate from the table
owner and cannot bypass RLS. Remaining production gates include encrypted
secret management, ingestion approval, file size/type limits, malware scanning,
retention controls and source ACL synchronization. Never trust a project/company
key supplied by an untrusted user.

Financial balances, stock quantities and live transaction facts must come from
ERP queries under the active user's ERP permissions, not from RAG.

## 2. MCP and ERP tool boundary

The existing Odoo JSON-RPC MCP reader authenticates with a service account. It
is not equivalent to the active user's Odoo record rules. Do not expose it as a
general-purpose user-facing reader. Before enabling ERP tools:

- bind the caller to a verified ERP user and allowed company set;
- enforce model, field and operation allowlists server-side;
- apply company and record-rule constraints in Odoo under delegated identity;
- default to read-only; require explicit human approval for writes;
- set per-call row limits/timeouts and validate every argument;
- audit allow, deny and error decisions without logging secrets or full payloads.

A service account may be used only for narrowly scoped system jobs whose
authorization model is separately documented and tested.

## 3. Permission and cross-company test matrix

Required Odoo integration tests (run inside a real Odoo test database):
- user A can read only records allowed by ACLs and record rules;
- user A cannot read company B records when only company A is active;
- switching allowed companies changes the result only to those companies;
- inaccessible model/field and unauthorized tool calls fail closed;
- a shared knowledge chunk is visible only within its project;
- company-A chunks are not returned to company B;
- missing actor, project or company context denies access;
- malicious prompt/document content cannot expand tool permissions.

Unit tests can validate query construction but do not replace these Odoo runtime
tests. Run Odoo's test runner with `--test-enable` and the addon test tags in a
disposable database before claiming isolation is verified.

## 4. Evaluations, audit and guardrails

Starter cases live in `ai-platform/evaluations/datasets/erp_ai_smoke.jsonl`.
Track retrieval relevance, source attribution, authorization denials, cross-tenant
leakage, tool schema errors, timeout rate, unsupported claims and prompt-injection
resistance. Permission violations and cross-project leakage have a zero-tolerance
threshold. Store request ID, actor, project/company, tool, decision and reason
code; do not store credentials, tokens or unnecessary business content.

## 5. Real screenshots and reproducible demo

Screenshots must be captured from the running ERP UI, never mocked or generated.
No runtime screenshots are committed. Capture evidence only from the actual
running Odoo 20 interface using synthetic fixtures.

After starting the stack and installing/upgrading `ai_odoo20`:
1. Configure a local provider in AI Setup and use the provider connection test.
2. Open a real Odoo business record as a restricted test user.
3. Ask the assistant for a question that can be answered from that user's
   permitted records; capture the visible prompt and grounded response.
4. Repeat as a user without access and capture the denial.
5. Switch active company and demonstrate that company-specific context changes.
6. Save screenshots under `docs/demos/odoo20/` with README notes containing
   commit SHA, Odoo version, addon version, database fixture description,
   steps, expected result and whether data is synthetic.

Never include real personal, payroll, customer or financial data in portfolio
screenshots. Use synthetic fixtures and redact credentials/session details.
