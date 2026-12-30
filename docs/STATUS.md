# Project Status — 2026-12-30

## Milestone 1 — AI Odoo 20 only

| Area | Current status |
|---|---|
| AI Odoo 20 addon | Implemented; version `20.0.1.12.0`; draft PR #18 remains open |
| Floating backend assistant | Implemented with conversation history, responsive layout, keyboard and accessibility behavior. Disposable CI and target WSL non-admin browser checks passed on desktop and 375px mobile; assistant interaction, history panel, keyboard focus, Escape handling, and viewport bounds verified. |
| Provider adapters | Ollama, OpenAI and Anthropic adapters implemented with automated success/error/timeout/malformed-response coverage. Target Ollama chat inference passed; live OpenAI/Anthropic acceptance remains unverified. |
| Shared Ollama | Existing shared service; target environment verified `qwen2.5:1.5b` chat inference and `nomic-embed-text` 768-dimensional embeddings. |
| PostgreSQL / pgvector | Existing PostgreSQL 16/pgvector service; shared RAG schema uses 768-dimensional embeddings. |
| Database runtime role | Target WSL provisioning confirmed backup-first conversion to restricted `ai_odoo_app`; no SUPERUSER/CREATEDB/CREATEROLE/BYPASSRLS; RAG tables owned by NOLOGIN `ai_rag_owner` with forced RLS. |
| RAG authorization | Project/company-scoped retrieval and approved-shared-document policy are implemented and covered by automated tests. A live end-to-end evaluation report against isolated synthetic fixtures is still pending. |
| MCP ERP tools | ERP-record reader remains disabled until verified delegated Odoo identity and native ACL/record-rule/company authorization are implemented. |
| Inventory diagnostics | Bounded, read-only review diagnostics; no automatic posting or complete financial reconciliation claims. |
| Automated CI | All five jobs passed on revision `3754bd17a9d255f23c5bf5af990110ed1c66f29e` in [run #52691070149](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52691070149). |
| Target-instance acceptance | Live RAG evaluation and representative target multi-user/multi-company acceptance remain open. |

## Explicit Milestone 1 exclusions

- AI Odoo 19
- AI ERPNext 15
- AI ERPNext 16
- Odoo Enterprise-specific certification
- Complete Trial Balance versus Stock Balance / Inventory Valuation reconciliation
- Payroll and salary data

## Release decision

Milestone 1 is **not yet accepted or ready to merge**. Automated CI, target browser, database-role, and Ollama checks are useful evidence, but they do not replace the pending live synthetic-fixture RAG evaluation and target multi-user/multi-company acceptance. Keep PR #18 in draft until the mandatory evidence is recorded. Do not describe CI as target-instance or production acceptance.
