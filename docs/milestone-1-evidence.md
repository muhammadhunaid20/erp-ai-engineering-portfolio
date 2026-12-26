# Milestone 1 — AI Odoo 20 verification evidence

## Scope and revision

- Scope: AI Odoo 20 and only the shared AI services required by that adapter.
- Explicit exclusions: AI Odoo 19, AI ERPNext 15, and AI ERPNext 16.
- Previous `develop` baseline: `7a06e4a515c113478f3972ad2e5b71257b14bf2d`.
- Previous addon version: `20.0.1.7.0`.
- Milestone 1 addon version: `20.0.1.8.0`.
- Latest reviewed feature revision: `342ce78ad937be1764c29a98bef078b868b5f6ef`.
- Earlier detailed lifecycle/RLS evidence revision: `a44037c11b8829de92af176ca623c0f290a0eca9`.
- Latest verification run: [GitHub Actions run #51968031163](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51968031163), successful on `2af516ba6c06cccceea26a964c1342efbb04cef0` (PR #18 head). All 5 jobs passed, including Odoo 20 runtime/lifecycle/RLS and Python 3.10/3.11/3.12 validation. Earlier runs [#655](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51937860148), [#619](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51936996605), [#618](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51915622885), and [#617](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51915627089) also passed.
- Earlier detailed lifecycle/RLS evidence run: [GitHub Actions run #605](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51885256569).
- Pull request: [#18 — Milestone 1: Odoo 20 chat history and security](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/pull/18).

## Automated verification — passed

| Check | Result |
|---|---|
| Python 3.10 Milestone 1 validation | 74 passed |
| Python 3.11 Milestone 1 validation | 74 passed |
| Python 3.12 Milestone 1 validation | 74 passed |
| Milestone 1 runtime-harness scope guard | Passed: rejects Odoo 19 and mismatched addon selections before Docker execution |
| Odoo 20 framework tests on the latest PR #18 revision | 22 tests on clean install and 20 on upgrade; 0 failed, 0 errors in both runs |
| Odoo 20 previous-version upgrade | Passed: baseline addon installed, upgraded to 20.0.1.8.0, existing workspace data retained |
| Legacy conversation migration | Passed: pre-existing workspace row received a conversation identifier |
| Odoo addon uninstall/reinstall | Passed |
| PostgreSQL backup and separate-database restore | Passed; pre-upgrade workspace record and shared RAG table verified after restore |
| PostgreSQL RLS verification | Passed with the separate non-owner MCP role; project/company isolation checks completed |
| Shared deployment Compose validation | Passed |
| MCP image build and smoke test | Passed; image ran as non-root UID 100 and imported MCP/psycopg successfully |
| Runtime shell harness syntax | Passed via `bash -n scripts/test_odoo_runtime.sh` |
| Python dependency consistency and compilation | Passed in the Python validation jobs |

The Odoo 20 runtime job used the official Odoo 20 image and installed `stock_account` so move-based valuation diagnostics were exercised against the Odoo 20 stock accounting model. The runtime test also verified that the Odoo database role and the separate MCP role operate under the intended RLS boundaries.

## Verified implementation areas

- Floating backend assistant registration and responsive/accessibility markup contract.
- Authenticated chat, conversation listing, history retrieval, new conversation, and deletion paths.
- Owner and active-company workspace isolation through normal Odoo ORM access.
- Provider settings restricted to system administrators; no silent provider fallback.
- Provider response, timeout, malformed-payload, and credential-error unit coverage.
- Payload-free Odoo audit events with administrator-only read access.
- Bounded response validation and retrieved-source/chunk citation verification.
- Project/company-scoped RAG retrieval, approved shared-document policy, and source/chunk attribution.
- MCP shared-ingestion approval gates; MCP ERP-record tools remain disabled until caller identity and delegated Odoo authorization are verified.
- Read-only Odoo 20 move-based valuation-linkage diagnostics and optional queue-job diagnostics.
- Evaluation dataset, adapter-driven runner, and zero-tolerance release-gate logic.

## Browser harness added

A non-destructive Playwright smoke harness is available at `scripts/test_odoo20_browser.py`. Its preflight/origin-validation and focus-wiring unit tests are included in Milestone 1 CI, and the Odoo 20 addon README documents installation and execution. It checks the floating launcher, dialog semantics, accessible composer/log, automatic focus and focus restoration, Escape handling including conversation history, and narrow viewport layout without sending messages or modifying ERP records. This is preparation for browser acceptance, **not evidence that the browser test has been run against a live Odoo instance**.

## Remaining acceptance evidence — not yet verified

These items must not be represented as completed solely because the code and CI checks pass:

1. **Live model evaluation:** run the complete evaluation dataset against a real configured Ollama/OpenAI/Anthropic inference endpoint. Provider unit tests and the Odoo provider-settings test use deterministic mocks; they are not live model results.
2. **Browser-level UX/accessibility:** run `scripts/test_odoo20_browser.py` against a live Odoo 20 instance with a non-admin test user, then save its output and tested backend paths. The harness and its preflight checks are now in the repository; no live browser session has yet been executed. Current CI does not run a full browser session.
3. **Production deployment configuration:** verify the target deployment's actual secret provisioning, database roles/grants, RLS settings, provider endpoint reachability, and backups. CI verifies the disposable test deployment and role separation, not the user's production environment.
4. **Business reconciliation:** this milestone supplies bounded diagnostic candidates only. It does not claim a complete Trial Balance versus Stock Balance reconciliation or calculate financial totals from partial samples.
5. **MCP ERP-record access:** intentionally disabled until a verified caller identity and delegated Odoo ACL/record-rule/company context are implemented and tested.
6. **Odoo Enterprise edition:** the automated runtime evidence is for the official Odoo 20 image used by CI; Enterprise-specific behavior has not been separately verified.

## Latest CI run — 2026-12-26

The PR #18 head `2af516ba6c06cccceea26a964c1342efbb04cef0` completed GitHub Actions run [#51968031163](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/51968031163) successfully. All five jobs passed: 74 tests on each of Python 3.10, 3.11, and 3.12; Odoo 20 runtime validation; and deployment validation. The Odoo 20 runtime log reports `0 failed, 0 error(s) of 22 tests` on clean installation and `0 failed, 0 error(s) of 20 tests` during the upgrade run, then verifies upgrade data preservation, addon uninstall/reinstall, restore into a separate rollback database, and project/company RLS using the separate non-owner MCP role. The job ends with an explicit PASS for Odoo RAG retrieval, framework tests, and PostgreSQL RLS.

## Release status

Automated CI on the current PR #18 head is green. This is not the same as complete milestone acceptance: neither live model evaluation against the configured provider nor the Playwright browser harness against the user's running Odoo instance has been executed. The user's recent authenticated chatbot smoke run was performed on PR #19's branch, not PR #18's head, so it is not attributed to this revision. The remaining acceptance evidence is listed explicitly rather than being treated as complete.

PR #18 remains a draft and has not been merged into `develop` or `main`. No Odoo 19 or ERPNext adapter implementation or validation is included in this milestone.
