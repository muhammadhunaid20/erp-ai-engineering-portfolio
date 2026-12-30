# Milestone 1 — progress tracker

Working status for AI Odoo 20. The original findings are in [AUDIT-REPORT.md](AUDIT-REPORT.md), which describes commit `42b29aa` and has not been rewritten. The release gate remains [the completion contract](../milestone-1-completion-contract.md).

- **Last updated:** 2026-12-30, paused at the owner's request
- **Release decision:** not ready; keep PR #18 in draft. Do not merge.

## Resume here

1. Fetch `feature/milestone-1-completion`; all finished work is on it. More than one session has pushed to this branch, so fetch before each push and never force.
2. Do the open tasks below in order. Task 7 unblocks task 13.
3. To use this version in an existing development database, back it up, pull, and upgrade the addon (`-u ai_odoo20`, version `20.0.1.13.0`). See [the operations runbook](../OPERATIONS-RUNBOOK.md). An untracked local `docs/milestone-1/` must be moved aside before pulling, because the branch now contains that folder.

## Verification results

Observed on 2026-12-30 for commit `eec3657`, the last code change:

| Check | Result |
|---|---|
| CI, push run | All five jobs passed: [52770383762](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52770383762) |
| Odoo framework tests | 60 run, 0 failed, 0 errors, in CI and locally |
| CI's selected repository tests | 88 passed on each of Python 3.10, 3.11 and 3.12 |
| **Full repository suite** (`python3 -m pytest`, local) | **146 passed, 2 failed.** Both failures are the stale `tests/test_runtime_harness.py` tests, which CI does not run (task 6) |
| CI browser check | Passed, `/web` only |
| Local browser check | Passed twice from a cold start on `/web`, the workspace list and form, and the stock list. Run on `4b23fd4`, not repeated since; no browser code changed after it |
| `scripts/validate_portability.py` | Passed |
| Fresh-machine script | Completed once in an isolated stack. Its check for existing containers was then moved earlier; the refusal was retested, the full fresh run was not |
| Credential rotation, backup, restore, embedding-dimension change | Completed in the same isolated stack |

Not run: the live evaluation suite, target-user acceptance, and live OpenAI or Anthropic calls.

## Task board

IDs match section 9 of the audit report.

### Done, with automated tests

- [x] 1. HTTP tests for all four chatbot routes, including administrator and company-switch cases (`tests/test_http_routes.py` in the addon)
- [x] 2. Conversations limited to their owner, administrators included (S1)
- [x] 3. Active company validated on the server over HTTP (S2)
- [x] 4. Provider key is write-only and never returned to the browser (S3)
- [x] 5. "Generate Response" disabled, so the chat route is the only path to a model (S4)
- [x] 8. Truncated and oversized provider responses handled (S6)
- [x] 10. Output validation: unsupported figures, references and citations, ungrounded document answers, and negations the source does not contain (S5)
- [x] 11. ERP access, field, record-rule and RAG isolation tests

### Partly done

- [ ] 9. Addon denials are audited and administrators have an audit view (S7). **Open:** MCP denials are not audited.
- [ ] 12. The browser script covers chat states, company switching, and list and form views. **Open:** CI still opens only `/web`; no real report page was checked; MCP has no functional tests.
- [ ] 15. The runbook, fresh-machine script, image overrides and loopback binding are done. **Open:** documents listed below, and result files in `.gitignore`.

### Not started

- [ ] 6. Run the whole test suite in CI and correct the two stale tests in `tests/test_runtime_harness.py` (T1). `ci.yml` still lists files by hand, so it does not run `test_llm_provider.py`, `test_odoo20_assistant_policy.py`, `test_deployment_stack.py`, `test_smoke.py` or `test_runtime_harness.py`.
- [ ] 7. Correct the evaluation cases and rubric, add fixture seeding, and make the chat loop exit non-zero on a failed case (E1, E2, T3)
- [ ] 13. Live evaluation report (needs 7)
- [ ] 14. Acceptance with representative target users and companies (needs the owner)
- [ ] 16. Requirement-to-code-to-test-to-evidence matrix; Issue #17 decisions; refreshed evidence; review of PR #18

## Notes for the open tasks

**Harness (`scripts/test_odoo_runtime.sh`).** Do not run it on a machine where port 8069 is in use: it publishes `127.0.0.1:8069`, uses a fixed project name, and `playwright install --with-deps` changes system packages. Planned: a unique project name, an ephemeral loopback port, a pinned Playwright version, `--with-deps` only in CI, `ODOO20_BROWSER_PATHS` with a list and a form, and removal of the unused `ollama` service in its Compose file.

**Evaluation.** The chat route now returns `decision` and `sources`; score on those instead of refusal phrases. Prove that a hostile document or product was actually retrieved before counting an injection case as passed. Any Odoo that joins `ai_shared` must use unique service names, because `db` and `web` can resolve to an existing stack there.

**MCP.** Audit denials without letting an audit failure turn a denial into an allow; bound embedding responses and handle incomplete reads as in the addon; add `RAG_SHARED_INGEST_APPROVED` to `.env.example` and remove its unused Odoo credentials.

**Documents still out of date:** `docs/STATUS.md`, `PRODUCT-STATUS.md`, `docs/testing/ERP-RUNTIME-VALIDATION.md`, `docs/milestone-1-evidence.md`, `docs/AI-ODOO20-RECRUITER-DEMO.md`, `docs/PORTABILITY-AND-REPRODUCIBILITY.md`, `deployment/README.md` (wrongly says the Ollama image is pinned) and the addon `README.md` (still describes key storage in system parameters).

## Known limitations

- The provider key is stored in plain text in PostgreSQL and therefore in backups. Users, administrators included, cannot read it over RPC.
- With `qwen2.5:1.5b`, exploratory questions showed invented policies and one reversed rule. The checks now reject those patterns, but a sentence that changes a document's meaning in another way, or a real figure under the wrong label, can still pass. Users must verify important answers.
- That small model also gave weak answers to a request for its system prompt and sometimes refused valid questions. These were informal checks, **not** the live evaluation in task 13.
- One early browser run failed on "Escape did not close the assistant dialog". It has not recurred, and the cause is unknown.

## Owner decisions and external blockers

| Item | Status |
|---|---|
| Can administrators read other users' chats? | Decided by `CLAUDE.md`: no. Implemented |
| Is Issue #17 in scope as well as the contract? | Decided by `CLAUDE.md`: reconcile it explicitly. Not yet done; streaming and per-user rate limits are not implemented |
| Live OpenAI and Anthropic acceptance | Blocked: needs approved keys and spending |
| Target multi-user, multi-company acceptance | Blocked: needs representative users |
| MCP ERP-record tools | Disabled by design until delegated identity exists |
| Odoo Enterprise | Outside this milestone |

## Update rules

1. Tick a task only when its code, automated test and evidence all exist. Record the commit and CI run in the log.
2. Tick contract gates in the contract itself, not here; then update the summary above.
3. Record failures and skipped tests as well as passes.

## Log

| Date | Commit | Entry |
|---|---|---|
| 2026-12-30 | `42b29aa` | Read-only audit completed. CI green on push and PR runs; local full suite 83 passed, 2 failed. No application changes. |
| 2026-12-30 | `6da5391` | First fully green CI after the security work ([52769277650](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52769277650)). The previous run, on `d9b3e3e`, failed in the browser step because harness steps did not share a filestore. |
| 2026-12-30 | `eec3657` | Deployment and runbook work. CI push run green; full local suite 146 passed, 2 failed. Work paused at the owner's request. |
