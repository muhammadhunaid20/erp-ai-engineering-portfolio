# Milestone 1 execution task — authoritative instructions

Read `/CLAUDE.md`, `docs/milestone-1-completion-contract.md`, GitHub Issue #17, the current `docs/milestone-1/AUDIT-REPORT.md` if present, and the current progress/evidence documents before editing.

## Mission

Complete the applicable AI Odoo 20 Milestone 1 scope on branch `feature/milestone-1-completion`. GitHub is the source of truth. Work only in this repository. Do not switch to another product adapter or create a second ERP/database/Ollama stack.

The user has authorized completion work and GitHub publication on this feature branch, but NOT merging PR #18 into develop/main. Preserve all unrelated changes, including local untracked audit reports.

## Phase 0 — reconcile evidence before coding

- Verify branch, HEAD, working tree, remote tracking state, and PR #18 head.
- Re-run the current focused tests and the full `python -m pytest` suite to establish a fresh baseline.
- Confirm every finding in the audit against current source; audit claims are leads, not unquestionable facts.
- Reconcile the 39-gate contract with Issue #17. Create a traceability matrix mapping every applicable criterion to code, tests, evidence, owner/external blocker, and status.
- Do not mark any item complete based on source-text assertions alone.

## Phase 1 — P0 security and critical flows (test first)

For each defect, add a regression test that fails before the fix, then implement the smallest safe correction:

1. Private conversations: enforce owner AND active-company scope in chat continuation, conversation listing, history retrieval, and deletion. Administrator status must not grant access to another user's private chats. Add admin-vs-owner HTTP/controller regression tests.
2. Active company: ensure the browser sends the active company context and the server validates it against the authenticated user's allowed companies before using it. Apply consistently to chat, history, conversations, delete, RAG, and audit scope. Reject invalid/unauthorized company IDs without existence hints. Add HTTP-level company-switch tests.
3. Provider secrets: make API-key settings write-only. RPC/default reads must never return stored key material. UI should show only a safe configured/not-configured state. Add RPC serialization tests.
4. Generate Response: remove the alternate path or route it through the same authorization, refusal, output-validation, and audit service as normal chat. Add tests for non-admin and cross-owner access.
5. Add HTTP-level tests for all four chatbot routes with mocked provider/RAG dependencies, including guest rejection, admin privacy, two users, two companies, denied record/field access, and safe errors.

Do not use `sudo()` for ERP business records. Do not weaken ACLs or record rules.

## Phase 2 — trustworthy tests and evaluation

6. Fix stale tests identified by the audit (including `tests/test_runtime_harness.py`) based on the current intended Odoo 20 harness; do not delete tests or loosen assertions to hide regressions.
7. Change CI to run the complete relevant repository test suite once the suite is green. Include `scripts/validate_portability.py`, shell syntax checks, Compose config, lockfile hash validation, compile checks, and dependency consistency. Keep Odoo 20 runtime and deployment validation jobs.
8. Fix evaluation cases/rubrics so they test the intended behavior. Prompt-injection tests must actually retrieve hostile synthetic documents/ERP fields. Add deterministic synthetic fixture seeding restricted to disposable databases. Fix the chat regression runner so any FAIL yields a non-zero exit status.
9. Run the live evaluation only against a dedicated disposable Odoo 20 database, synthetic data, and a least-privilege test user. Store sanitized report artifacts; never commit prompts/responses containing real ERP data or secrets.
10. Add positive and negative functional tests for allowed ERP reads, field access, record rules, company isolation, RAG project/company RLS, MCP tools and denial audit paths.
11. Fix provider truncated/oversized response handling and bounded error handling. Add tests.
12. Strengthen output validation for unsupported factual amounts/totals and citation integrity. Do not pretend regex can prove semantic truth; use evidence-aware checks and conservative refusal where validation is insufficient.
13. Ensure audit events distinguish allowed, denied, refused, error, and completed decisions; never store prompts, answers, secrets, or sensitive record values. Add access-controlled audit UI if required by the contract.

## Phase 3 — portability and reproducibility

14. Keep setup, scripts, lock files, Compose, test fixtures, Claude instructions and operational docs in GitHub. Avoid laptop-specific paths and undocumented manual steps.
15. Pin or explicitly document image/dependency mutability and digest override behavior. Ensure developer convenience tags are not represented as immutable release pins.
16. Provide one documented fresh-machine path: prerequisites, clone, safe environment-file creation, setup, service startup, addon installation, provider configuration, test and cleanup.
17. Make test/runtime harness ports configurable or isolated so it cannot collide with a developer's existing Odoo stack. Runtime tests must be disposable and must never touch a user's running database/volumes.
18. Document browser-test dependencies as test-only, separate from production addon/container dependencies.
19. Add backup/restore/rollback and embedding-model/dimension migration procedures. Do not claim a live external provider acceptance unless actually run with approved credentials. Ollama is the default target acceptance provider unless scope is explicitly changed.

## Phase 4 — UX, diagnostics, operations, and documentation

20. Verify the floating assistant on backend home, forms, lists, and reports; test loading, error, empty, keyboard, focus, and mobile states.
21. Verify screen context is bounded and untrusted and cannot change authorization.
22. Verify read-only diagnostics are permission-checked and clearly label incomplete samples; do not infer accounting/inventory reconciliation from incomplete data.
23. Reconcile Issue #17 requests for operational monitoring, workflow exceptions/stuck jobs, prompt/version management, retries/health, and streaming. Implement applicable safe scope or explicitly document exclusions and rationale in the contract/matrix; do not silently omit them.
24. Correct documentation drift and update README, setup guide, runtime guide, evidence report, progress report, and recruiter/demo claims to match verified behavior.

## Execution and reporting rules

- Work in small dependency-ordered workstreams. After each workstream, run focused tests and relevant runtime checks.
- Run full tests and CI-equivalent checks before considering the workstream complete.
- Use the disposable runtime harness only; do not stop, recreate, or modify the user's existing Odoo/DB/Ollama containers or volumes.
- Do not expose secrets in terminal output, artifacts, reports, commits, or GitHub Actions logs.
- Keep every incomplete or externally blocked gate unchecked and clearly identify what evidence or access is missing.
- Commit and push completed, reviewed work to `feature/milestone-1-completion` in small commits, preserving history. Never force-push.
- Do not merge PR #18, change its base, close Issue #17, or create a release.
- If a required action risks existing user data, needs unavailable credentials/target users, or requires an irreversible decision, stop that action and document the blocker rather than guessing.
- Maintain `docs/milestone-1/AUDIT-REPORT.md`, `PROGRESS.md`, and the traceability/evidence matrix with exact commit SHAs, test commands, counts, failures, skipped tests, CI run URLs, and runtime environment details.
- Final report must separate: verified complete, implemented but unverified, blocked by external owner/environment, and not implemented. Do not declare 100% until every applicable gate has reproducible evidence.
