# Milestone 1 — Odoo 20 Completion Contract

This document is the release gate for Milestone 1. A capability is complete only when its implementation, automated tests, runtime evidence, security evidence, and operator documentation are present.

Ticked gates are backed by [the traceability matrix](milestone-1/TRACEABILITY.md) and [the evidence report](milestone-1-evidence.md), last updated 2027-01-01. The milestone is **not** complete: one gate (output validation) is open below, and target-user acceptance is outstanding.

## Scope and release boundary

**The only ERP application in scope is AI Odoo 20.** All Milestone 1 implementation, integration, runtime verification, security testing, evaluation, documentation, and acceptance work must target Odoo 20.

**Explicitly out of scope:** AI Odoo 19, AI ERPNext 15, and AI ERPNext 16. No implementation, integration, compatibility work, regression testing, runtime verification, or feature-parity claim for these adapters is part of Milestone 1. Their existence in the repository or in unrelated repository-wide CI checks does not make them Milestone 1 deliverables.

Milestone 1 uses the existing shared AI services where required by AI Odoo 20. Do not introduce duplicate PostgreSQL/pgvector, Ollama, or deployment stacks.

## Non-negotiable acceptance gates

### A. Installation and operations
- [x] Install the AI Odoo 20 addon into a clean disposable Odoo 20 database.
- [x] Upgrade from the immediately previous supported addon version without data loss.
- [x] Uninstall/reinstall behavior and documented rollback are verified.
- [x] Provider setup is administrator-only; secrets never appear in logs, RPC responses, or audit payloads.
- [x] Ollama and each supported cloud provider have positive, negative, timeout, malformed-response, and unavailable-endpoint tests.
- [x] Deployment uses the existing shared PostgreSQL/pgvector and Ollama services; no duplicate stack is introduced.

### B. User experience and conversation lifecycle
- [x] Floating assistant is available throughout the Odoo 20 backend and does not break standard navigation.
- [x] Open/close, loading, error, empty-response, keyboard, narrow-screen, and accessibility states are tested.
- [x] Conversations persist per user and company, are isolated by ACLs/record rules, and have explicit retention/deletion behavior.
- [x] Screen context is treated as untrusted metadata and never expands data permissions.

### C. Authorization and data boundaries
- [x] Every ERP read uses the authenticated Odoo 20 user environment and standard ORM access checks.
- [x] Model access, field access, record rules, allowed companies, and multi-company switching are tested.
- [x] Unauthorized requests disclose no record values, identifiers, counts, or existence hints.
- [x] Tests cover at least two users, two security roles, and two companies.
- [x] The Odoo PostgreSQL runtime login is separate from the bootstrap administrator and has no SUPERUSER, CREATEDB, CREATEROLE, or BYPASSRLS privilege; RAG tables are owned by a NOLOGIN role and Odoo has SELECT-only access to knowledge chunks.
- [x] RAG results are scoped by project and company; shared documents are explicitly marked and approved.
- [x] RAG is never used as the source of truth for live balances or transactional facts.
- [x] MCP ERP-record tools remain disabled until verified caller identity and delegated Odoo authorization are implemented.

### D. Security and guardrails
- [x] User prompts, ERP field values, screen metadata, and retrieved documents are explicitly treated as untrusted input.
- [x] Prompt-injection cases are tested in direct prompts, retrieved documents, and ERP record values.
- [x] Tool allowlists, argument schemas, authorization-before-execution, bounded result sizes, and denial paths are tested.
- [x] Secrets, credentials, and sensitive fields are excluded from prompts, responses, and telemetry.
- [ ] Output validation rejects malformed, unsupported, or unauthorized claims and does not fabricate source citations.
- [x] Error messages are safe and do not reveal credentials, SQL, stack traces, or internal configuration.
- [x] Audit events record actor, company/project scope, tool/action, decision, reason code, and request correlation without storing secrets or full sensitive payloads.

### E. RAG, MCP, diagnostics, and evaluation
- [x] Embedding model, dimensions, endpoint, chunking, metadata, and migration compatibility are validated.
- [x] Retrieval returns source identifiers and relevance metadata and enforces project/company isolation.
- [x] MCP knowledge tools have input bounds, project scoping, ingestion policy, and audit tests.
- [x] ERP diagnostics use permission-checked live Odoo 20 queries and label incomplete samples; no financial reconciliation is inferred from truncated samples.
- [x] Evaluation runner executes the JSONL cases rather than merely storing them.
- [x] Evaluation suite includes authorization, cross-company/project isolation, prompt injection, tool safety, RAG attribution, refusal correctness, and unsupported-claim cases.
- [x] Release thresholds are zero tolerance for unauthorized disclosure and cross-tenant leakage; other quality thresholds are explicit and reproducible.

### F. Verification and release evidence
- [x] Python unit/contract tests relevant to the Odoo 20 AI application and its shared services pass on supported Python versions.
- [x] Odoo 20 disposable runtime installation and integration tests pass.
- [x] Odoo 20 integration tests cover the critical security and conversation flows.
- [x] Shared-service Compose validation and MCP image smoke tests pass where those services are used by AI Odoo 20.
- [x] A release evidence report records commit SHA, commands, test counts, CI run URL, known limitations, and failed/skipped tests.
- [x] No requirement is marked complete solely because code exists or a CI job is green.
- [x] No Odoo 19, ERPNext 15, or ERPNext 16 work or verification is required or included in the Milestone 1 acceptance decision.

## Previously verified baseline

Commit `7a06e4a515c113478f3972ad2e5b71257b14bf2d` on `develop` had a successful repository CI run. That historical run included checks for multiple adapters, but those checks are not Milestone 1 deliverables and do not expand the scope beyond AI Odoo 20.

That baseline did **not** prove the full milestone. Later evidence is in the documents linked at the top. MCP ERP-record access remains intentionally disabled pending delegated authorization.

## Working rule

Update this contract only when corresponding Odoo 20 implementation and evidence are available. Keep unresolved items unchecked. Do not merge the feature branch into `main` or `develop`, or declare Milestone 1 complete, until all mandatory Odoo 20 gates are satisfied or an explicitly documented scope decision is approved.
