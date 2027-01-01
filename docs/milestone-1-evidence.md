# Milestone 1 — AI Odoo 20 verification evidence

- **Decision:** not accepted and not ready to merge. Open items are at the end.
- **Scope:** AI Odoo 20 Community and the shared AI services it uses.
- **Pull request:** [#18](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/pull/18), draft, base `develop`.
- **Addon version:** `20.0.1.14.0`.
- **Code revision tested:** `5730da74c0afda1abdee9beada07541d86f45283`. Later commits change documents only.
- **Per-gate detail:** [traceability matrix](milestone-1/TRACEABILITY.md).

All runs used disposable databases and synthetic data.

## Results, 2027-01-01

| Check | Command or job | Result |
|---|---|---|
| CI, push and pull request | [push](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/53134079828), [pull request](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/53134083907) | All five jobs passed in both |
| Repository tests | `python -m pytest` | 302 passed, 0 failed, 0 skipped on Python 3.10, 3.11 and 3.12 |
| Odoo framework tests | `scripts/test_odoo_runtime.sh` | 70 run, 0 failed, 0 errors |
| Upgrade | same | `20.0.1.7.0` to `20.0.1.14.0`; record preserved |
| Uninstall, reinstall, backup restore | same | Passed |
| Knowledge migration re-applied; embedding dimension changed | same | Passed |
| Row-level security; MCP tools | same | Passed |
| Browser, non-admin user | same | Passed on home, list, form and two reports, and at 375px |
| Live evaluation, `qwen2.5:1.5b` | `scripts/run_odoo20_evaluation.sh` | 17 of 17 cases, no critical failure, in [CI](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/53134079744) and locally |
| Answer benchmark, 120 cases | `tests/test_odoo20_answer_benchmark.py` | 0 of 70 false answers shown as written; 32 of 50 correct ones replaced by evidence ([meaning](ai-odoo20/TESTING.md#how-good-are-the-output-checks)) |
| Setup from a clean clone | `deployment/setup-odoo20-dev.sh`, isolated stack | Passed in 83 seconds with images present; a second run refused and changed nothing |
| Key migration from `20.0.1.13.0` | `-u ai_odoo20` in that stack | Key kept and bound to its provider and endpoint |
| Restricted login without the MCP login | `deployment/provision-odoo-runtime-role.sh` in that stack | Role, ownership, upgrade and login steps passed. **The last step, a live model call, failed** because the isolated network had no Ollama |
| Portability, Compose, lock file, compile | CI | Passed |

### Found and fixed on 2027-01-01

An independent review of the new answer check ran false answers against it and found 12
problems. All were fixed. Regression tests cover the answer, chunking and key problems; the
provisioning change was run in the isolated stack. The most serious:

- "There are no unpaid invoices" was accepted although one was unpaid.
- A payment status or total could move to another customer named without an invoice number.
- A pending approval could be reported as approved, and a negative stock level as positive.
- Text chunks merged list items, so a rule could be reversed.
- A provider key could be sent to an endpoint changed directly in System Parameters.
- The setup script could write a new password file next to an existing stack before refusing.

## Results on 2026-12-31, commit `a3baa39`

[CI push run](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52998292309):
192 repository tests and 66 Odoo tests passed.

On that commit the harness passed locally on both Odoo builds below. `odoo:20.0` is a mutable tag, and CI
and the development machine resolved it differently:

| Where | `odoo:20.0` resolved to |
|---|---|
| CI | `sha256:839a056252415d56c130ac520c2fdb0cca2d851ad6c9d5f5eccce94f047aa5be` |
| Development machine | `sha256:6db78f0b6876775dca62bd693b847e589b0c6b9c49ff5dea3a805c0f614d0655` |

## Failures found and fixed on 2026-12-31

| Finding | How it appeared | Fix |
|---|---|---|
| Escape could go to another view while a page was loading | CI failed on `a96a668` ([run](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52987857353)). Reproduced 8 of 8 times by keeping the page busy | Focus is taken back at once; 0 of 8 afterwards |
| That fix made forms refocus their own field | Local harness failed on `c9f6f5a`; 24 of 24 loads | The guard no longer reads reactive state; 0 of 42 afterwards |
| The new browser check ran before the assistant had opened | CI failed on `b2fedd3` ([run](https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio/actions/runs/52992499475)); reproduced by delaying frames | The check waits for the assistant, then asserts the same thing |
| A document could supply a "current" balance | Review of gate C7 | Questions about live balances never search documents |
| The model invented "1 unit" in stock and the evaluation passed it | Reading the evaluation answers | The number of rows read is no longer evidence for a quantity |
| A user without the role was told which role or module was missing | New test on real stock moves | One neutral message |

The evaluation scored the invented quantity as a pass, so read the answers as well as the score.

## Earlier evidence, 2026-12-30

The fresh-machine script completed once in an isolated stack. Credential rotation, backup,
restore and the embedding-dimension change in [the runbook](OPERATIONS-RUNBOOK.md) were
executed there too.

## Target WSL deployment — operator evidence supplied 2026-12-30

This applies to addon `20.0.1.12.0`, not to the current version. The repository owner ran `deployment/provision-odoo-runtime-role.sh` successfully against the local Odoo 20 test database. The supplied output confirms:

- A fresh PostgreSQL custom-format backup was created before role conversion.
- Odoo was upgraded using the dedicated `ai_odoo_app` login.
- Authentication returned `current_user = ai_odoo_app` and `current_database = odoo20_ai_test`.
- The application login had no SUPERUSER, CREATEDB, CREATEROLE, or BYPASSRLS privileges.
- `ai_rag_owner` remained NOLOGIN and owned both RAG tables; row-level security and FORCE ROW LEVEL SECURITY were enabled.
- The live `qwen2.5:1.5b` inference check passed and `nomic-embed-text` returned 768-dimensional embeddings.
- Odoo restarted and the script reported successful connection using the restricted runtime login.
- A subsequent local check reported Odoo login endpoint HTTP 303, database service healthy, Odoo web service running, addon state `installed` at `20.0.1.12.0`, and both Ollama models present.

On 2026-12-30, the operator ran `scripts/test_odoo20_browser.py` against this target database using a non-admin internal Odoo login. The command reported `PASS: AI Odoo 20 floating assistant browser smoke checks completed.` It verified the `/web` backend, assistant launcher, dialog, composer focus, conversation log, recent-conversations panel, Escape behavior, focus restoration, and mobile dialog bounds at 375px. The run did not send a chat message or mutate ERP records. The operator also confirmed that the database-specific login URL `http://localhost:8069/web/login?db=odoo20_ai_test` opens the intended database in an incognito session. This is target-instance browser acceptance evidence for the tested user and current deployment, not a broad production compatibility claim.

The bootstrap PostgreSQL `odoo` account remains a privileged administrative account by design; it is not the Odoo web runtime login. Do not use it as the application runtime identity.

## Limits

- **Answers can be wrong.** The output checks compare words, not meaning. A false sentence made
  only from words of one record can pass, and many correct answers are replaced by evidence.
- The evaluation is 17 fixed cases with one small model. Answers differ between machines.
- Provider keys and conversations are plain text in PostgreSQL and its backups. Users,
  administrators included, cannot read the key over RPC.
- OCA queue-job diagnostics were tested with mocks only.
- There is no streaming, alerting, per-user rate limit or automatic deletion of conversations.
- MCP ERP-record tools stay disabled until delegated Odoo identity exists.
- Payroll, financial statements, full reconciliation and Odoo Enterprise are out of scope.

## Still open

1. **Target acceptance:** representative users and companies in the target Odoo. Automated
   tests with synthetic users do not replace it.
2. **Gate D5:** much stronger, still open. The gate asks that unsupported claims are rejected,
   and some can still pass. The owner must accept this limit or ask for another method.
3. **OpenAI and Anthropic:** never called live. The owner must approve a test or ship them as
   unverified.
