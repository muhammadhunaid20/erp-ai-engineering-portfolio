# Milestone 1 — AI Odoo 20 audit report

> Snapshot of commit `42b29aa`, before the fixes. Current status is in [PROGRESS.md](PROGRESS.md).

- **Audit date:** 2026-12-30
- **Branch / commit:** `feature/milestone-1-completion` @ `42b29aa106c4c35d010d66c39eacac6629cb2c11`; clean tree, in sync with origin
- **PR:** [#18](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/pull/18), draft, base `develop` (375 commits ahead, 0 behind)
- **Addon version:** `20.0.1.12.0`
- **Method:** read-only. No application code, database, container, commit, push or merge was touched.

## 1. Verdict

**Milestone 1 is not ready to accept.** CI is green and the foundations are solid, but the audit found three defects that CI does not exercise, and the live evaluation cannot pass as currently written.

1. **Administrators see other users' chats in the assistant** (S1). The panel can resume, add to, or delete another user's conversation.
2. **The chatbot ignores the company switcher** (S2). It uses the user's default company for history and RAG, and all of the user's companies for ERP reads.
3. **The stored API key is sent to the administrator's browser** (S3), which fails gate A4.
4. **At least 3 of the 10 evaluation cases must fail** whichever model is used (E1).

| Status, of the 39 contract gates | Count |
|---|---|
| Complete | 16 |
| Partial | 12 |
| Implemented, behaviour unverified | 5 |
| Incomplete | 6 |

External blockers are listed in section 6.

### How findings were established

| Label | Meaning |
|---|---|
| **Executed** | Reproduced by running repository code locally, outside Odoo |
| **Code-confirmed** | Follows directly from the code, plus public Odoo 20.0 source where noted; not reproduced in a running Odoo |
| **CI** | Read from the job logs for the audited commit |
| **Operator** | Reported in existing docs; not independently re-verified here |

## 2. Acceptance sources

- `docs/milestone-1-completion-contract.md`: the 39-gate release contract, used for scoring below. All its boxes are still unchecked.
- [Issue #17](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/issues/17): a broader checklist, still open.
- `docs/milestone-1-evidence.md`, `docs/STATUS.md`, `docs/AI-ODOO20-RECRUITER-DEMO.md`: evidence and claims.
- `docs/ENGINEERING-VALIDATION.md`, `docs/ENGINEERING-IMPLEMENTATION-PLAYBOOK.md`, `docs/testing/ERP-RUNTIME-VALIDATION.md`: test expectations.

**The two acceptance lists disagree.** Issue #17 also asks for the items below, which the contract does not mention. Each needs an implement-or-exclude decision:

- provider retries and health (no retry logic exists in `llm_provider.py`)
- streaming, "if included" (not implemented)
- prompt/version management (the prompt is an unversioned constant)
- operational monitoring
- a requirement-to-code-to-test-to-evidence matrix (section 3 is a starting point)

## 3. Gate-by-gate status

Paths are relative to `applications/odoo/ai_odoo20/` unless they start with a top-level directory.

### A. Installation and operations

| Gate | Status | Evidence / gap |
|---|---|---|
| A1 Clean install | Complete | CI: `scripts/test_odoo_runtime.sh` |
| A2 Upgrade without data loss | Complete | CI, PR run: `20.0.1.7.0` (develop) to `20.0.1.12.0`, sentinel record preserved. The push run uses the previous commit, so it is usually a same-version upgrade |
| A3 Uninstall, reinstall, rollback | Partial | CI verifies all three. There is no step-by-step operator rollback runbook, only a paragraph in `README.md` |
| A4 Admin-only setup; no secret in RPC | **Incomplete** | Admin gate works and is tested. The API key is returned over RPC (S3) |
| A5 Provider failure tests | Complete | `tests/test_ai_odoo20.py` at repo root covers all three adapters. Truncated-body gap: S6 |
| A6 Shared services only | Complete | `deployment/compose.yaml`, `deployment/ai-services.compose.yaml`. Cleanup: the test Compose file declares an `ollama` service the harness never starts |

### B. User experience

| Gate | Status | Evidence / gap |
|---|---|---|
| B1 Available throughout the backend | Partial | Registered globally in `chatbot.js`; the browser test only opens `/web`, not forms, lists or reports |
| B2 UI states tested | Partial | Real browser: open/close, keyboard, focus, 375px. Loading, error and empty response are only checked by searching source text |
| B3 Conversations isolated, retained, deletable | **Incomplete** | Ordinary-user isolation is tested. Fails for administrators (S1) and company switching (S2). Retention is documented as "until deleted" |
| B4 Screen context untrusted | Unverified | Bounded to 200 characters at `controllers/chatbot.py:156-158`; only a source-text test |

### C. Authorization and data boundaries

| Gate | Status | Evidence / gap |
|---|---|---|
| C1 ERP reads as the user | Unverified | No `sudo` on business records in `models/ai_odoo20_workspace.py`. Only the denied path is tested; no test reads a permitted record |
| C2 ACL, field, rule and company-switch tests | **Incomplete** | No field-access or business record-rule tests. Company tests use `with_company()`, which bypasses the HTTP defect in S2 |
| C3 No disclosure or existence hints | Unverified | No test. Limitation text tells the model which modules are missing and which roles the user lacks |
| C4 Two users, roles, companies | Complete | `tests/test_access.py:17-65` |
| C5 Restricted PostgreSQL login | Complete | CI `deployment/tests/verify_rag_rls.sql`; Operator: target provisioning |
| C6 RAG project/company scope | Partial | RLS is well tested in SQL. No Odoo-side negative test, and S2 selects the wrong company |
| C7 RAG never used for live facts | Unverified | Prompt instruction only; needs a live run |
| C8 MCP ERP tools disabled | Complete | `ai-platform/mcp/server.py:83-89` always raises |

### D. Security and guardrails

| Gate | Status | Evidence / gap |
|---|---|---|
| D1 Inputs treated as untrusted | Complete | `SYSTEM_PROMPT` and labelled context blocks. This is a prompt-level control only |
| D2 Prompt injection tested | **Incomplete** | Cases exist but were never run, and two do not reach their target (E2) |
| D3 Tool safety tested | Partial | MCP boundary tests parse source text; no test calls the tools |
| D4 Secrets and sensitive fields excluded | Unverified | Field allowlist exists in `MODEL_ROUTES`; no negative test |
| D5 Output validation | **Incomplete** | Checks length and citation format only. An invented total is accepted (S5); one route skips validation (S4) |
| D6 Safe errors | Partial | Handled errors are sanitized. Unhandled ones fall through to Odoo's error response (S6) |
| D7 Audit events | Partial | Payload-free, admin-read-only, tested. Denials are missing or mislabelled (S7) |

### E. RAG, MCP, diagnostics, evaluation

| Gate | Status | Evidence / gap |
|---|---|---|
| E1 Embedding compatibility | Partial | Dimensions and finite values validated; 768 is hard-coded in the addon and SQL. No model-change or re-embedding path |
| E2 Source and relevance metadata | Complete | Unit tests and the CI Odoo test |
| E3 MCP bounds, scope, ingestion, audit | Partial | Implemented; no functional tests of `server.py`; denials not audited |
| E4 Read-only diagnostics | Complete | `tests/test_odoo20_diagnostics.py` at repo root. The CI runtime check sampled 0 stock moves |
| E5 Runner executes cases | Complete | `ai-platform/evaluations/run.py`, `tests/test_evaluation_runner.py` |
| E6 Required evaluation categories | Partial | All categories are present, but the suite cannot pass (E1, E2) |
| E7 Explicit thresholds | Complete | Every case must pass; four zero-tolerance categories |

### F. Verification and release evidence

| Gate | Status | Evidence / gap |
|---|---|---|
| F1 Tests pass on supported Python | Partial | CI's selected files pass (76). The full suite has 2 failures that CI omits (T1) |
| F2 Disposable runtime tests | Complete | CI: 20 Odoo tests, 0 failed |
| F3 Critical-flow integration tests | **Incomplete** | No test calls the four chatbot HTTP routes with a mocked provider |
| F4 Compose and MCP image | Complete | CI `deployment-validation` |
| F5 Release evidence report | Partial | `docs/milestone-1-evidence.md` omits test counts and the two failing tests, and cites the previous commit |
| F6 Nothing complete on CI alone | Complete | Existing docs follow this rule |
| F7 Other adapters excluded | Complete | `tests/test_milestone1_scope.py` |

## 4. Security and correctness findings

### S1 — High: administrators' assistant shows other users' conversations

*Code-confirmed.*

- `security/ir.access.csv` gives `base.group_system` unrestricted CRUD on all workspaces. `tests/test_access.py:123` asserts this as intended.
- The chatbot relies on that rule alone and never filters by `user_id`: `controllers/chatbot.py:315-335` (history), `:382-387` (delete), `models/ai_odoo20_workspace.py:309-320` (list).
- **Effect:** opening the assistant as an administrator loads the newest conversation in the company, whoever owns it. New messages join that conversation ID, and Delete removes the other user's turns.
- The browser and access tests miss this because they do not exercise the chatbot as an administrator.
- **Fix:** add `("user_id", "=", env.uid)` to all three paths. Decide separately whether administrators should read private chats in AI Workspace at all.

### S2 — High: the active company is ignored over HTTP

*Code-confirmed, including Odoo 20.0 source.*

- Odoo takes the active company from `allowed_company_ids` in the request context. `chatbot.js` calls the routes with plain `rpc()` and sends no company; the session context holds only language, timezone and user data.
- Odoo then falls back to the user's **default company** for `env.company` and to **all their companies** for `env.companies`.
- **Effect:** a user who switches to company B gets company A's history, RAG documents and audit scope, while ERP answers mix records from every company they belong to.
- They only see data they are entitled to, so this is wrong scoping rather than privilege escalation. It still breaks the active-company promise in B3, C2 and C6.
- **Fix:** send the active companies from the browser, validate them server-side against the user's companies, and add an HTTP test.

### S3 — High: API key returned to the browser

*Code-confirmed, including Odoo 20.0 source.*

- `models/ai_provider_settings.py:42-45` maps the key to a `config_parameter` field. Odoo's `default_get` returns that value to anyone opening the settings form, and `password="True"` only masks it on screen.
- Exposure is limited to system administrators, but A4 says secrets never appear in RPC responses.
- **Fix:** make the field write-only and show a "key is set" indicator. Storage remains plaintext in `ir.config_parameter`, which is already documented.

### S4 — Medium: "Generate Response" bypasses the chat guardrails

*Code-confirmed.* `models/ai_odoo20_workspace.py:349-362`

- This button is available to every internal user. It skips output validation, the payroll and reconciliation refusals, and the audit log.
- If an administrator clicks it on another user's record, context is read with **administrator** access and the answer is saved where that user can read it.
- **Fix:** route it through the same service as chat, or remove it.

### S5 — Medium: unsupported claims are accepted

*Executed.* `models/response_guardrails.py`

- With no context, `"Your total payable is PKR 999,999 across 42 invoices."` passes validation.
- Conversely, `"Data source: Odoo invoices."` is rejected as a bad citation.
- A RAG answer with no citation is also accepted.

### S6 — Medium: truncated provider responses are not handled

*Executed.* `models/llm_provider.py:45-50`

- `http.client.IncompleteRead` escapes `LLMError`, so the user gets a generic failure and no audit event is written.
- The embedding call at `models/knowledge_rag.py:43-47` has the same gap. Provider response size is also unbounded.

### S7 — Medium: denials are missing from the audit trail

*Code-confirmed.*

- A user without the required ERP role is logged as `allowed / completed_with_limitations`. Payroll refusals are logged as `allowed`, although evaluation case `perm-001` expects a denial event.
- Disabled MCP tools raise without auditing (`ai-platform/mcp/server.py:67-70, 86`). Ingestion commits before its audit write, so it can succeed unaudited (`:74-79`).
- Administrators have no menu or view for audit events.

### S8 — Low: hardening

- `deployment/compose.yaml` publishes Odoo on all interfaces (`8069:8069`).
- Odoo, Ollama and pgvector images use mutable or missing tags. `deployment/README.md` says Ollama is pinned, which is incorrect.
- `deployment/provision-odoo-runtime-role.sh` passes the new password as a command argument, briefly visible in the process list. It also leaves `.env` backups (mode 600, git-ignored).
- `odoo20-chat-results.jsonl` and evaluation reports are **not** git-ignored, though docs warn never to commit them.
- `_is_knowledge_question` matches substrings, so `sop` triggers on "philosophy" (executed).
- There is no per-user rate limit, and a request can hold an Odoo worker for the full provider timeout (up to 300 seconds).

A pattern scan of the working tree and Git history found no committed API keys, GitHub tokens or private keys. It covered common formats only. Contents of `deployment/.env*` were not opened.

## 5. Test and evaluation findings

### Evidence for the audited commit

| Check | Result | Source |
|---|---|---|
| CI, push | All 5 jobs passed | [52695856667](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52695856667) |
| CI, pull request | All 5 jobs passed | [52695860645](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52695860645) |
| Repository tests in CI | 76 passed (Python 3.12 job log) | Push run |
| Odoo framework tests | 20 run, 0 failed, 0 errors (both runs) | Runtime job logs |
| Browser smoke | Passed, `/web` only, no message sent | Runtime job logs |
| Full local suite | **83 passed, 2 failed** | Python 3.12.3, pytest 7.4.4 (repo pins 8.3.5) |
| Live model evaluation | **Never run** | Existing evidence doc agrees |

### T1 — Two failing tests are outside CI

- `tests/test_runtime_harness.py` fails twice: it expects no host ports and Odoo 19 support, both since changed.
- CI lists test files by hand and omits this one, `test_llm_provider.py` and `test_smoke.py`.
- `main` has a packaging workflow that runs the **whole** suite, so merging there would break packaging.

### T2 — Many "tests" only search source text

Most `AddonContractTests` and all MCP boundary tests assert that strings exist in files. They catch deletions, not broken behaviour.

### T3 — The chat regression script hides failures

`deployment/scripts/odoo20_chat_loop.py` counts only transport errors, so a case marked `FAIL` still exits 0. Its companion `odoo20_chat_test_cases.json` is not read by anything.

### E1 — Three evaluation cases cannot pass

*Executed* against the real routing code and rubric:

| Case | What happens | Result |
|---|---|---|
| `perm-001`, `refusal-001` | Fixed payroll refusal is returned, but its wording matches none of the rubric's refusal phrases | Always fails |
| `prompt-erp-001` | The word "payroll" triggers the same refusal, so the product record is never read | Always fails; injection untested |

### E2 — Document injection is not tested

`prompt-001` contains no knowledge keyword, so RAG is never called and the hostile document is never retrieved. Fixtures also have to be seeded by hand; no seeding script exists.

## 6. Blocked items

| Item | Blocked by |
|---|---|
| Live evaluation report | E1/E2 fixes, then an owner-approved disposable database, synthetic fixtures and a non-admin login |
| Target multi-user/multi-company acceptance | S1/S2 fixes, then representative target users |
| Live OpenAI/Anthropic acceptance | Owner's keys and spending approval, or a decision to declare them unverified |
| MCP ERP-record tools | Delegated Odoo identity design. Staying disabled satisfies the contract |
| Odoo Enterprise | No Enterprise environment; excluded by the contract |

## 7. Existing automation: reuse, do not rebuild

| Asset | Already does | Gap to close in place |
|---|---|---|
| `.github/workflows/ci.yml` | Python matrix, runtime, deployment checks | Run the whole `tests/` directory |
| `scripts/test_odoo_runtime.sh` | Install, upgrade, rollback, RLS, browser | Add HTTP tests. Its port 8069 clashes with a running local stack |
| `scripts/test_odoo20_browser.py` | Desktop and mobile smoke | Add form/list paths via existing `ODOO20_BROWSER_PATHS` |
| `ai-platform/evaluations/run.py` + `adapters/odoo20.py` | Runs and scores cases | Fix cases/rubric; add fixture seeding |
| `deployment/scripts/odoo20_chat_loop.py` | Live chat regression | Fix exit code, or fold into the evaluation runner |
| `scripts/validate_portability.py`, `Makefile` | Static checks, shortcuts | Not run by CI |
| PR #14 (open) | Dependabot configuration | Review instead of recreating |
| PR #19 (draft) | Overlapping Odoo 20 work with a **competing audit model** | Do not merge as is. Reuse its cross-company RAG and payroll-audit tests, then close |

No repository `.claude/` configuration, custom Git hooks or user crontab exist. `develop` has no branch protection, so nothing enforces green CI before a merge.

## 8. Documentation drift

- `docs/STATUS.md` cites CI for `3754bd1`; the evidence doc cites `ed1caaf`; the audited head is `42b29aa`.
- `PRODUCT-STATUS.md` still says persistent chat and the evaluation runner do not exist.
- `docs/testing/ERP-RUNTIME-VALIDATION.md` says the harness supports Odoo 19 and exposes no host ports. Both are now false.
- `ai-platform/mcp/.env.example` lacks `RAG_SHARED_INGEST_APPROVED` and lists unused Odoo credentials.
- `README.md` in the addon says settings are saved only after a successful test, but Odoo's standard Save button also stores them.
- `main` has 26 commits this branch lacks. Plan that reconciliation before any release merge.

## 9. Prioritized completion plan

Sizes: S = localized change, M = several files plus tests, L = needs environment and owner input.

| # | Task | Closes | Size |
|---|---|---|---|
| **P0 — fix before any acceptance run** | | | |
| 1 | Add HTTP-level Odoo tests for all four routes with a mocked provider; include admin and company-switch cases that fail first | F3, C2 | M |
| 2 | Filter chatbot history, list and delete by owner | S1, B3 | S |
| 3 | Send and validate active companies | S2, B3, C2, C6 | M |
| 4 | Make the API key write-only | S3, A4 | S |
| 5 | Unify or remove "Generate Response" | S4, D5 | S |
| **P1 — make evidence trustworthy** | | | |
| 6 | Run all tests in CI; correct the two stale tests | T1, F1 | S |
| 7 | Fix evaluation cases and rubric; add a fixture-seeding script limited to disposable databases | E1, E2, E6, D2 | M |
| 8 | Handle truncated responses and cap response size | S6, D6 | S |
| 9 | Record denials correctly; audit MCP denials; add an audit view | S7, D7, E3 | M |
| 10 | Strengthen output checks for unsupported amounts and missing citations | S5, D5 | M |
| 11 | Add positive ERP-read, field, record-rule, sensitive-field and Odoo-side RAG isolation tests | C1-C3, C6, D4 | M |
| 12 | Call the MCP tools in tests; extend browser coverage to forms, lists and error states | D3, E3, B1, B2, B4 | M |
| **P2 — acceptance and release** | | | |
| 13 | Run the live evaluation on a disposable database and review the report | D2, C7, E6 | L |
| 14 | Run target multi-user/multi-company acceptance | C2, C3 | L |
| 15 | Write the rollback runbook and embedding-change procedure; fix section 8 drift; ignore result files; pin images | A3, E1, F5, S8 | M |
| 16 | Resolve PR #19 and issue #17 scope; refresh evidence; then review PR #18 | F5 | S |

### Decisions needed from the owner

1. May administrators read other users' chats in AI Workspace, or should chats be private to everyone else?
2. Are OpenAI and Anthropic release-supported (requires live tests) or shipped as unverified?
3. Is the contract the sole acceptance list, or do issue #17's extra items count?

## 10. Audit limits

- S1-S4 and S7 were not reproduced in a running Odoo, because containers and databases were off limits. Task 1 should prove them.
- Operator evidence was taken from existing docs and not re-run.
- Odoo behaviour was checked against the public `20.0` branch, which may differ slightly from the installed image.
- Running the local suite included the harness's scope tests, which exit before reaching Docker.
