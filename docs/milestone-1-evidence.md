# Milestone 1 — AI Odoo 20 verification evidence

## Scope and revision

- Scope: AI Odoo 20 Community and only the shared AI services required by this adapter.
- Current PR: [#18 — Milestone 1 completion](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/pull/18), base branch `develop`.
- Latest CI-verified implementation revision: `4c448e45c82dcf35e1d79f2e7949e3b022452e03`.
- Addon version: `20.0.1.12.0`.
- Explicit exclusions: AI Odoo 19, AI ERPNext 15, AI ERPNext 16, full financial reconciliation, and unverified Odoo Enterprise-specific behavior.

## Automated verification — passed

The latest fully verified revision passed [GitHub Actions run #52617013423](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52617013423). All five jobs passed:

- Python 3.10, 3.11, and 3.12 Milestone 1 test matrices.
- Odoo 20 disposable runtime validation.
- Deployment and shared MCP image validation.

The Odoo 20 runtime job created a disposable database, installed the addon, ran Odoo framework tests, applied the upgrade from the base revision, verified a preserved application record and shared RAG schema, uninstalled/reinstalled the addon, restored a pre-upgrade PostgreSQL backup into a separate rollback database, and checked project/company RLS using a non-owner MCP role.

The same runtime job created a non-admin Odoo user and ran the actual Playwright browser harness. The log reports:

```text
PASS: AI Odoo 20 floating assistant browser smoke checks completed.
Checked backend paths: /web
Checked desktop and 375px mobile viewport; no chat message or ERP mutation was performed.
PASS: ai_odoo20 installed; framework, RAG, PostgreSQL RLS, and non-admin browser checks passed.
```

The Odoo framework access suite creates two ordinary users, a system administrator, and two companies. It verifies workspace owner privacy, active-company isolation, chat-history privacy, admin-only provider setup, and audit access. These are disposable CI fixtures, not proof of authorization against every user's live production data.

Provider adapter unit tests cover Ollama, OpenAI, and Anthropic success responses, missing cloud credentials, HTTP authentication errors, timeouts, unavailable endpoints, malformed JSON, non-object payloads, and empty responses. These are deterministic adapter tests; they do not constitute live endpoint acceptance for every cloud provider.

## Target WSL deployment — operator evidence supplied 2026-12-30

The repository owner ran `deployment/provision-odoo-runtime-role.sh` successfully against the local Odoo 20 test database. The supplied output confirms:

- A fresh PostgreSQL custom-format backup was created before role conversion.
- Odoo was upgraded using the dedicated `ai_odoo_app` login.
- Authentication returned `current_user = ai_odoo_app` and `current_database = odoo20_ai_test`.
- The application login had no SUPERUSER, CREATEDB, CREATEROLE, or BYPASSRLS privileges.
- `ai_rag_owner` remained NOLOGIN and owned both RAG tables; row-level security and FORCE ROW LEVEL SECURITY were enabled.
- The live `qwen2.5:1.5b` inference check passed and `nomic-embed-text` returned 768-dimensional embeddings.
- Odoo restarted and the script reported successful connection using the restricted runtime login.
- A subsequent local check reported Odoo login endpoint HTTP 303, database service healthy, Odoo web service running, addon state `installed` at `20.0.1.12.0`, and both Ollama models present.

The local browser harness and live evaluation runner have **not** yet been run against this target database. On 2026-12-30, the operator created the dedicated Python environment at `~/.venvs/odoo20-browser`, installed Playwright 1.66.1, installed the missing `libatomic1` runtime dependency, and verified Chromium 1260 is present in the Playwright browser cache. This confirms browser tooling is ready, not that the target browser test has passed. The target browser check remains pending the non-admin run; the disposable CI browser check above did pass.

The bootstrap PostgreSQL `odoo` account remains a privileged administrative account by design; it is not the Odoo web runtime login. Do not use it as the application runtime identity.

## Verified implementation areas

- Floating assistant is registered in the Odoo backend and supports responsive/accessibility interaction behavior.
- Authenticated chat, conversation listing, history retrieval, new conversation, and deletion paths.
- Conversation ownership and active-company isolation through normal Odoo ORM access.
- Provider configuration and connection testing restricted to system administrators; no silent provider fallback.
- Payload-free audit metadata for chat, history, provider tests/errors, invalid output, and conversation deletion.
- Bounded model output and validation of citations against retrieved source/chunk pairs.
- Project/company-scoped pgvector retrieval with approved-shared-document policy and graceful retrieval failure handling.
- PostgreSQL RAG tables are owned by a separate NOLOGIN role and protected by forced RLS.
- Odoo runtime database login is separate from bootstrap administrator and has no superuser/database-creation/role-creation/RLS-bypass privileges; Odoo has SELECT-only access to shared knowledge chunks.
- Payroll/salary requests are blocked by a deterministic Community-scope response before ERP context retrieval, RAG, or LLM invocation.
- Trial Balance versus Stock Balance/Inventory Valuation requests are explicitly declined until complete, comparable report-engine data is available.
- Reporting-date requests do not treat today's date as proof of the latest reporting period.
- Read-only, bounded Odoo 20 inventory valuation diagnostics; optional queue-job diagnostics are role-gated.
- MCP shared ingestion is disabled unless both explicit environment approvals are enabled.
- MCP ERP-record tools remain disabled until verified caller identity and delegated Odoo ACL/record-rule/company authorization are implemented.

## Remaining acceptance evidence — not yet verified

1. **Live evaluation dataset:** seed the documented synthetic fixtures in a dedicated disposable Odoo 20 evaluation database, then run the complete JSONL dataset against the live Ollama provider. Review the report and answer quality. The runner is implemented but a live report has not been produced.
2. **Target browser acceptance:** Playwright 1.66.1 and Chromium 1260 are now installed in the target WSL environment. Run `scripts/test_odoo20_browser.py` against the WSL deployment using a non-admin internal Odoo user. CI's disposable browser acceptance passed, but the target instance has not yet been tested.
3. **Live multi-user/company acceptance:** CI tests cover two ordinary users, an administrator, and two companies. A separate acceptance pass with representative target-instance users and company memberships is still required.
4. **Cloud-provider live acceptance:** Ollama inference and embeddings were verified in the target environment. Live positive/negative/timeout acceptance against OpenAI and Anthropic endpoints has not been performed; do not configure paid cloud endpoints without explicit approval.
5. **Complete financial reconciliation:** not implemented in this milestone. Bounded ORM samples are not sufficient to calculate or claim complete Trial Balance versus Stock Balance/Inventory Valuation totals.
6. **MCP ERP-record access:** intentionally disabled pending verified delegated identity and native Odoo authorization.
7. **Odoo Enterprise:** Enterprise-specific behavior has not been separately validated.

## Safe scope boundaries

- This milestone targets Odoo 20 Community; Enterprise-specific behavior is not certified.
- Payroll, payslips, wages, and salary data are out of scope for this Community adapter.
- A complete Trial Balance versus Stock Balance/Inventory Valuation reconciliation is not claimed.
- Inventory diagnostics are bounded, read-only review candidates. They do not post, repair, or reconcile accounting entries.
- API keys are stored in Odoo system configuration parameters; this addon does not provide a dedicated encrypted secrets vault.
- Do not use production data for evaluation fixtures. Use synthetic sentinels only in a dedicated disposable database.

## Release status

Automated CI is green on `4c448e45c82dcf35e1d79f2e7949e3b022452e03` (run #52617013423), including the Python 3.10/3.11/3.12 validation matrix, disposable Odoo 20 runtime validation, and deployment/shared MCP validation. Do not infer target-instance browser or live RAG acceptance from CI; those remain separate gates. The target WSL deployment has passed backup-first runtime-role provisioning, restricted-login upgrade, live Ollama inference, and 768-dimensional embedding checks.

Milestone 1 is **not yet fully accepted or ready to merge**. The live evaluation report, target-instance browser run, and target-instance multi-user/company acceptance remain outstanding. OpenAI/Anthropic live endpoint acceptance is also outstanding if those providers remain release-supported. PR #18 remains a draft and has not been merged into `develop` or `main`.
