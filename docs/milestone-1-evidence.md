# Milestone 1 — AI Odoo 20 verification evidence

## Scope and revision

- Scope: AI Odoo 20 and only the shared AI services required by that adapter.
- Current PR: [#18 — Milestone 1 completion](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/pull/18), base branch `develop`.
- Latest CI-verified implementation revision: `c8c766ea6ab0fa2e9bfc75172602937cb4f35d57`.
- Addon version at this revision: `20.0.1.12.0`.
- Explicit exclusions: AI Odoo 19, AI ERPNext 15, AI ERPNext 16, and unverified Odoo Enterprise-specific behavior.

## Automated verification — passed

The latest CI-verified implementation revision `c8c766ea6ab0fa2e9bfc75172602937cb4f35d57` passed [GitHub Actions run #52570580280](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52570580280). All five jobs passed: Python 3.10, 3.11, and 3.12 validation; Odoo 20 runtime validation; and deployment validation. The Odoo runtime job passed addon lifecycle/framework tests, PostgreSQL RLS checks, and real Playwright desktop/mobile browser smoke checks against a disposable Odoo 20 instance while authenticated as a non-admin user. The earlier runs [#51971040793](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51971040793) and [#51971033899](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51971033899) remain historical passing evidence for the earlier `a5e0603` revision.

The Odoo 20 runtime job in the preceding successful run [#51970729029](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51970729029) reported:
- 22 framework tests on clean install: 0 failures, 0 errors.
- 20 framework tests on upgrade: 0 failures, 0 errors.
- Upgrade data preservation and legacy conversation migration.
- Addon uninstall/reinstall.
- PostgreSQL custom-format backup and restore into a separate rollback database.
- Project/company RLS checks using a separate non-owner MCP role.
- pgvector RAG retrieval and deployment validation.

The latest run also completed the disposable Odoo 20 lifecycle and PostgreSQL RLS checks, including the dedicated `ai_rag_owner` table owner, a non-superuser Odoo runtime role without database CREATE privilege, read-only Odoo access to knowledge chunks, and separate non-owner MCP access. The historical 22-install/20-upgrade test counts above are retained as counts from the earlier run; the current run is not assigned those counts.

## Verified implementation areas

- Floating assistant registered in the Odoo backend, with responsive and accessible interaction behavior.
- Authenticated chat, conversation listing, history retrieval, new conversation, and deletion paths.
- Conversation ownership and active-company isolation through normal Odoo ORM access.
- Provider configuration and connection testing restricted to system administrators; no silent provider fallback.
- Payload-free audit metadata for chat, history, provider tests/errors, invalid output, and conversation deletion.
- Bounded model output and validation of citations against retrieved source/chunk pairs.
- Project/company-scoped pgvector retrieval with approved-shared-document policy and graceful retrieval failure handling.
- PostgreSQL migration creates/hardens a NOLOGIN `ai_rag_owner`, keeps the pgvector extension administrator-owned, and grants only scoped permissions to Odoo and MCP logins.
- Odoo runtime database provisioning keeps database ownership with the bootstrap administrator; the application login receives CONNECT/TEMPORARY, schema USAGE/CREATE, ownership of Odoo application relations, and SELECT-only access to knowledge chunks.
- Payroll/salary requests are blocked by a deterministic Community-scope response before ERP context retrieval, RAG, or LLM invocation.
- Trial Balance versus Stock Balance/Inventory Valuation requests are explicitly declined until complete, comparable report-engine data is available.
- Reporting-date requests do not treat today's date as proof of the latest reporting period.
- Read-only, bounded Odoo 20 inventory valuation diagnostics; optional queue-job diagnostics are role-gated.
- MCP shared ingestion is disabled unless both explicit environment approvals are enabled.
- MCP ERP-record tools remain disabled until verified caller identity and delegated Odoo ACL/record-rule/company authorization are implemented.

## Remaining acceptance evidence — not yet verified

These items must not be represented as completed solely because code and CI checks pass:

1. **Live model evaluation:** run the evaluation dataset against a real configured Ollama/OpenAI/Anthropic endpoint on this PR revision.
2. **Target browser acceptance:** CI now runs the full Playwright desktop and 375px mobile smoke checks against a disposable Odoo 20 backend using a non-admin user. The same script still needs to be run against the user's actual WSL/Odoo deployment to verify its installed assets, screens, and session configuration.
3. **Target deployment security:** run the new `deployment/provision-odoo-runtime-role.sh` against the backed-up WSL database, then verify actual database role attributes/grants, RLS, secret provisioning, provider endpoint reachability, and backups in the target environment.
4. **Multi-user/company acceptance:** verify record-rule and company isolation with representative non-admin users and target data.
5. **Complete financial reconciliation:** not implemented in this milestone. Bounded ORM samples are not sufficient to calculate or claim complete Trial Balance versus Stock Balance/Inventory Valuation totals.
6. **MCP ERP-record access:** intentionally disabled pending verified delegated identity and native Odoo authorization.
7. **Odoo Enterprise:** Enterprise-specific behavior has not been separately validated.

## Safe scope boundaries

- This milestone targets Odoo 20 Community; Enterprise-specific behavior is not certified.
- Payroll, payslips, wages, and salary data are out of scope for this Community adapter. An Enterprise-specific adapter is future work.
- A complete Trial Balance versus Stock Balance/Inventory Valuation reconciliation is not claimed.
- Inventory diagnostics are bounded, read-only review candidates. They do not post, repair, or reconcile accounting entries.
- API keys are stored in Odoo system configuration parameters; this addon does not provide a dedicated encrypted secrets vault.
- The live Odoo browser test, live provider evaluation, and target-environment deployment checks remain operator acceptance steps.

## Release status

Automated CI is green on PR #18 implementation revision `c8c766ea6ab0fa2e9bfc75172602937cb4f35d57` (run #52570580280), including full disposable-instance browser smoke checks. Milestone 1 is **not yet locally accepted or ready to merge**: live provider evaluation, live browser verification, and target-environment security/multi-user checks remain outstanding. The local database upgrade and acceptance checks must be performed only after a verified backup. PR #18 remains a draft and has not been merged into `develop` or `main`.
