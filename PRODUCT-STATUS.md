# AI ERP Product Status

This page distinguishes checked implementation evidence from the longer-term product direction. Status reflects code and test evidence in this branch; it is not a production certification.

## At-a-glance

| Product | Confirmed implementation / test evidence | Not yet established |
|---|---|---|
| AI App Odoo 19 | Addon foundation, workspace menu/list/form; static Python/manifest/XML checks | Runtime install, live provider inference, global chatbot, RAG, MCP, production authorization |
| AI App Odoo 20 | Private saved conversations, validated company switching, write-only provider key, permission-checked ERP reads, scoped document retrieval, output checks, audit view, diagnostics; tested in a disposable Odoo 20 and by a live evaluation with a small local model. See the [evidence report](docs/milestone-1-evidence.md) | Acceptance by target users, live OpenAI/Anthropic calls, streaming, Enterprise, production certification |
| AI App ERPNext v15 | Frappe app foundation, Desk assistant assets, Ollama-compatible API, guest rejection/current-document permission check | Multi-provider setup UI, live model verification, RAG, MCP, full permission matrix and production validation |
| AI App ERPNext v16 | Frappe app foundation, Desk assistant assets, Ollama-compatible API; local Ollama chat test reported | Clean install/upgrade, full permission matrix, RAG, MCP and production validation |
| Shared AI platform | Text/Markdown chunking, Ollama embeddings, pgvector with forced row-level security, project/company-scoped retrieval, evaluation runner with synthetic fixtures; MCP knowledge tools that audit allowed, denied and failed calls; ERP reader disabled | Delegated ERP identity for MCP, company-specific MCP retrieval, production deployment |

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

The evaluation suite runs against a disposable Odoo with a real local model. A passing
report covers its cases and that model only.

## Release gates

1. Clean install, upgrade and uninstall on exact supported ERP versions.
2. Provider configuration, secret handling, failures, timeouts and real inference.
3. Authenticated-user ACL, record-rule and cross-company isolation on every path.
4. Prompt injection, data exfiltration and unauthorized tool/action prevention.
5. Automated tests, audit coverage, security review, backup/restore and docs.
6. Compatibility tests for supported Community/Enterprise and Frappe variants.

Update this matrix only when corresponding implementation and test evidence exists.
