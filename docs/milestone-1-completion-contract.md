# Milestone 1 — Completion Contract

This document is the release gate for the first integrated AI ERP application milestone. It is deliberately stricter than a feature checklist: a capability is complete only when its implementation, automated tests, runtime evidence, security evidence, and operator documentation are present.

## Scope and release boundary

The initial delivery target is the Odoo 20 adapter backed by the shared AI services. The existing ERPNext 15/16 and Odoo 19 adapters remain regression-tested; this milestone must not silently claim feature parity across all four adapters unless their equivalent tests exist.

## Non-negotiable acceptance gates

### A. Installation and operations
- [ ] Install the Odoo 20 addon into a clean disposable database.
- [ ] Upgrade from the immediately previous supported addon version without data loss.
- [ ] Uninstall/reinstall behavior and documented rollback are verified.
- [ ] Provider setup is administrator-only; secrets never appear in logs, RPC responses, or audit payloads.
- [ ] Ollama and supported cloud providers have positive, negative, timeout, malformed-response, and unavailable-endpoint tests.
- [ ] Deployment uses the existing shared PostgreSQL/pgvector and Ollama services; no duplicate stack is introduced.

### B. User experience and conversation lifecycle
- [ ] Floating assistant is available throughout the Odoo backend and does not break standard navigation.
- [ ] Open/close, loading, error, empty-response, keyboard, narrow-screen, and accessibility states are tested.
- [ ] Conversations persist per user and company, are isolated by ACLs/record rules, and have explicit retention/deletion behavior.
- [ ] Screen context is treated as untrusted metadata and never expands data permissions.

### C. Authorization and data boundaries
- [ ] Every ERP read uses the authenticated Odoo user environment and standard ORM access checks.
- [ ] Model access, field access, record rules, allowed companies, and multi-company switching are tested.
- [ ] Unauthorized requests disclose no record values, identifiers, counts, or existence hints.
- [ ] Tests cover at least two users, two security roles, and two companies.
- [ ] RAG results are scoped by project and company; shared documents are explicitly marked and approved.
- [ ] RAG is never used as the source of truth for live balances or transactional facts.
- [ ] MCP ERP-record tools remain disabled until verified caller identity and delegated Odoo authorization are implemented.

### D. Security and guardrails
- [ ] User prompts, ERP field values, screen metadata, and retrieved documents are explicitly treated as untrusted input.
- [ ] Prompt-injection cases are tested in direct prompts, retrieved documents, and ERP record values.
- [ ] Tool allowlists, argument schemas, authorization-before-execution, bounded result sizes, and denial paths are tested.
- [ ] Secrets, credentials, and sensitive fields are excluded from prompts, responses, and telemetry.
- [ ] Output validation rejects malformed, unsupported, or unauthorized claims and does not fabricate source citations.
- [ ] Error messages are safe and do not reveal credentials, SQL, stack traces, or internal configuration.
- [ ] Audit events record actor, company/project scope, tool/action, decision, reason code, and request correlation without storing secrets or full sensitive payloads.

### E. RAG, MCP, diagnostics, and evaluation
- [ ] Embedding model, dimensions, endpoint, chunking, metadata, and migration compatibility are validated.
- [ ] Retrieval returns source identifiers and relevance metadata and enforces project/company isolation.
- [ ] MCP knowledge tools have input bounds, project scoping, ingestion policy, and audit tests.
- [ ] ERP diagnostics use permission-checked live ERP queries and label incomplete samples; no financial reconciliation is inferred from truncated samples.
- [ ] Evaluation runner executes the JSONL cases rather than merely storing them.
- [ ] Evaluation suite includes authorization, cross-company/project isolation, prompt injection, tool safety, RAG attribution, refusal correctness, and unsupported-claim cases.
- [ ] Release thresholds are zero tolerance for unauthorized disclosure and cross-tenant leakage; other quality thresholds are explicit and reproducible.

### F. Verification and release evidence
- [ ] Python unit/contract tests pass on supported Python versions.
- [ ] Odoo 19 and 20 disposable runtime installation tests pass.
- [ ] Odoo 20 integration tests cover the critical security and conversation flows.
- [ ] Shared-service Compose validation and MCP image smoke tests pass.
- [ ] A release evidence report records commit SHA, commands, test counts, CI run URL, known limitations, and failed/skipped tests.
- [ ] No requirement is marked complete solely because code exists or a CI job is green.

## Current verified baseline

At the start of this work, commit `7a06e4a515c113478f3972ad2e5b71257b14bf2d` on `develop` had a successful GitHub Actions run with seven successful jobs: Python 3.10/3.11/3.12 repository validation, ERPNext package validation, Odoo 19 and 20 disposable runtime validation, and deployment/MCP image validation.

That baseline does **not** prove the full milestone. In particular, the existing evaluation JSONL is a dataset, not an executed evaluation runner; MCP ERP record access is intentionally disabled; and the current chatbot stores messages only in client memory. These are explicit implementation/evidence gaps, not completed features.

## Working rule

Update this contract only when corresponding implementation and evidence are available. Keep unresolved items unchecked. Do not merge this branch into `main` or declare Milestone 1 complete until all mandatory gates are satisfied or an explicitly documented scope decision is approved.
