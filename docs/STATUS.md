# Project Status — 2026-12-29

## Milestone 1 — AI Odoo 20 only

| Area | Current status |
|---|---|
| AI Odoo 20 addon | Implemented; version `20.0.1.12.0`; draft PR #18 remains open |
| Floating backend assistant | Implemented with conversation history, responsive layout, keyboard and accessibility behavior; live browser acceptance pending |
| Provider adapters | Ollama, OpenAI and Anthropic adapters implemented; automated success/error/timeout/malformed-response tests included; live endpoint evaluation pending |
| Shared Ollama | Existing shared service; `qwen2.5:1.5b` chat and `nomic-embed-text` embeddings used in local smoke checks |
| PostgreSQL / pgvector | PostgreSQL 16 and pgvector-backed RAG schema; 768-dimensional embedding contract |
| RAG authorization | Project/company RLS migration with dedicated NOLOGIN `ai_rag_owner`; Odoo read-only knowledge access; MCP separate non-owner login |
| Odoo DB runtime login | Dedicated `ai_odoo_app` provisioning script and Compose configuration committed; conversion in target WSL database still requires operator execution |
| MCP ERP tools | ERP-record reader remains disabled until verified delegated Odoo identity and native ACL/record-rule enforcement exist |
| Inventory diagnostics | Bounded, read-only review diagnostics; no automatic posting or financial reconciliation claims |
| Automated CI | All five jobs passed on implementation revision `0ee78826` in [run #52542676017](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52542676017) |
| Live acceptance | Provider evaluation, browser smoke test, and multi-user/multi-company target-environment checks remain open |

## Explicit Milestone 1 exclusions

- AI Odoo 19
- AI ERPNext 15
- AI ERPNext 16
- Odoo Enterprise-specific certification
- Complete Trial Balance versus Stock Balance / Inventory Valuation reconciliation
- Payroll and salary data

## Release decision

Milestone 1 is **not yet accepted or ready to merge**. Automated checks do not replace live provider evaluation, browser interaction, target database role/RLS verification, or multi-user/multi-company acceptance. Keep PR #18 in draft until the mandatory evidence is recorded. Do not use this status file as proof that any unchecked target-environment gate has passed.
