# AI ERP Product Status

This page distinguishes checked implementation evidence from the longer-term product direction. Status reflects code and test evidence in this branch; it is not a production certification.

## At-a-glance

| Product | Confirmed implementation / test evidence | Not yet established |
|---|---|---|
| AI App Odoo 19 | Addon foundation, workspace menu/list/form; static Python/manifest/XML checks | Runtime install, live provider inference, global chatbot, RAG, MCP, production authorization |
| AI App Odoo 20 | AI workspace, AI Setup, provider adapters, inference connection test, chatbot endpoint/UI | Persistent chat, streaming, complete per-user RAG/MCP, comprehensive multi-company isolation, production certification |
| AI App ERPNext v15 | Frappe app foundation, Desk assistant assets, Ollama-compatible API, guest rejection/current-document permission check | Multi-provider setup UI, live model verification, RAG, MCP, full permission matrix and production validation |
| AI App ERPNext v16 | Frappe app foundation, Desk assistant assets, Ollama-compatible API; local Ollama chat test reported | Clean install/upgrade, full permission matrix, RAG, MCP and production validation |
| Shared AI platform | Text/Markdown chunking, Ollama embeddings, pgvector schema and project/company-scoped retrieval foundation; starter evaluation dataset; MCP knowledge tools with minimal audit events; unscoped Odoo service-account reader disabled | Runtime ingestion/retrieval on local stack, delegated ERP identity, production RLS, full audit coverage, automated eval runner, cross-company ERP integration tests, real screenshots |

## Shared platform implementation notes

The RAG implementation supports UTF-8 `.txt` and `.md` documents, Ollama
`nomic-embed-text` embeddings (768 dimensions by default), pgvector storage,
source hashes and chunk metadata. The MCP service exposes shared project
knowledge search and opt-in ingestion. Company-specific retrieval is not
exposed through MCP until verified actor/company context exists.

The MCP Odoo JSON-RPC service-account reader has been changed to fail closed.
A privileged service account is not equivalent to the logged-in ERP user's
ACLs and record rules. Do not re-enable it without delegated identity and
runtime isolation tests.

The evaluation JSONL file is starter test data only. It is not a passed
evaluation result. Local baseline at implementation start: 20 tests passed and
6 subtests passed; Docker Compose config validated. No containers were running,
so live database/embedding tests and application screenshots have not yet
been captured.

## Release gates

1. Clean install, upgrade and uninstall on exact supported ERP versions.
2. Provider configuration, secret handling, failures, timeouts and real inference.
3. Authenticated-user ACL, record-rule and cross-company isolation on every path.
4. Prompt injection, data exfiltration and unauthorized tool/action prevention.
5. Automated tests, audit coverage, security review, backup/restore and docs.
6. Compatibility tests for supported Community/Enterprise and Frappe variants.

Update this matrix only when corresponding implementation and test evidence exists.
