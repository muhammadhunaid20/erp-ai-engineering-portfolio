# Milestone 1 — progress tracker

Working status for AI Odoo 20. The release gate is [the completion contract](../milestone-1-completion-contract.md).

- **Last updated:** 2027-01-01
- **Release decision:** not ready; keep PR #18 in draft. Do not merge.
- **Results:** [evidence report](../milestone-1-evidence.md). **Per gate:** [traceability matrix](TRACEABILITY.md).
- **Original findings:** [AUDIT-REPORT.md](AUDIT-REPORT.md) describes `42b29aa` and has not been rewritten.

## Resume here

1. Fetch `feature/milestone-1-completion`. Several sessions push to it, so fetch before each push and never force.
2. Do not edit the addon in a checkout that is mounted into a running Odoo. Use a separate worktree.
3. To use this version in an existing development database, back it up, pull, and upgrade the
   addon (`-u ai_odoo20`). See [the operations runbook](../OPERATIONS-RUNBOOK.md).

## Task board

IDs match section 9 of the audit report.

- [x] 1-13. Security, validation, tests, evaluation cases and the live evaluation
- [ ] 14. Acceptance with representative target users and companies. **Blocked: needs the owner**
- [x] 15. Runbook, fresh-machine path, image overrides, document corrections
- [x] 16. Traceability matrix, Issue #17 positions, refreshed evidence

## Owner decisions

| Item | Status |
|---|---|
| Target multi-user, multi-company acceptance (task 14) | Open: needs representative users |
| Gate D5: accept [the remaining limit](../ai-odoo20/SECURITY.md#what-it-cannot-do) of the per-statement check, or ask for another method | Open |
| OpenAI and Anthropic: approve a live test, or ship as unverified | Open |
| Issue #17: agree to leave out streaming and alerting | Proposed in the matrix; needs confirmation |
| PR #19 overlaps this branch with a competing audit model | Open: close or keep |
| `main` has 26 commits that this branch lacks, with conflicts | Open: plan before any release to `main` |
| Administrators cannot read other users' chats | Decided by `CLAUDE.md`; implemented |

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
| 2026-12-31 | `a3baa39` | Tasks 6, 7, 9, 12, 13, 15 and 16 closed. Six defects found and fixed; two CI runs failed on the way. Results are in the evidence report. |
| 2027-01-01 | `5730da7` | Answers are checked per statement; 12 review findings fixed; provider key bound to its target; engineering guide added. D5 stays open. |
