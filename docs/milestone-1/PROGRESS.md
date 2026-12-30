# Milestone 1 — progress tracker

Working status for AI Odoo 20. Findings and evidence are in [AUDIT-REPORT.md](AUDIT-REPORT.md); the release gate remains [the completion contract](../milestone-1-completion-contract.md).

- **Last updated:** 2026-12-30, at commit `42b29aa`
- **Phase:** audit finished; implementation not started
- **Release decision:** not ready; keep PR #18 in draft

## Gate summary

| Area | Complete | Partial | Unverified | Incomplete | Total |
|---|---|---|---|---|---|
| A. Installation and operations | 4 | 1 | 0 | 1 | 6 |
| B. User experience | 0 | 2 | 1 | 1 | 4 |
| C. Authorization and data | 3 | 1 | 3 | 1 | 8 |
| D. Security and guardrails | 1 | 3 | 1 | 2 | 7 |
| E. RAG, MCP, evaluation | 4 | 3 | 0 | 0 | 7 |
| F. Verification and evidence | 4 | 2 | 0 | 1 | 7 |
| **Total** | **16** | **12** | **5** | **6** | **39** |

## Task board

IDs match the plan in section 9 of the audit report.

### P0 — fix before any acceptance run

- [ ] 1. HTTP-level tests for all four chatbot routes, including admin and company-switch cases
- [ ] 2. Limit chatbot history, list and delete to the owner (S1)
- [ ] 3. Honour the active company over HTTP (S2)
- [ ] 4. Stop returning the API key to the browser (S3)
- [ ] 5. Unify or remove "Generate Response" (S4)

### P1 — make evidence trustworthy

- [ ] 6. Run the full test suite in CI and correct two stale tests (T1)
- [ ] 7. Fix evaluation cases and rubric; add fixture seeding (E1, E2)
- [ ] 8. Handle truncated and oversized provider responses (S6)
- [ ] 9. Audit denials correctly, including MCP; add an audit view (S7)
- [ ] 10. Strengthen output validation (S5)
- [ ] 11. Add ERP access, field, record-rule and RAG isolation tests
- [ ] 12. Add functional MCP tests and wider browser coverage

### P2 — acceptance and release

- [ ] 13. Live evaluation report (blocked: needs 7 and a disposable database)
- [ ] 14. Target multi-user/multi-company acceptance (blocked: needs 2, 3 and test users)
- [ ] 15. Rollback runbook, documentation fixes, image pins, ignore rules
- [ ] 16. Resolve PR #19 and issue #17 scope; refresh evidence; review PR #18

## Owner decisions

| Decision | Status |
|---|---|
| Can administrators read other users' chats in AI Workspace? | Open |
| Are OpenAI and Anthropic release-supported or unverified? | Open |
| Is the contract the only acceptance list, or does issue #17 also count? | Open |

## Update rules

1. Tick a task only when its code, automated test and evidence all exist. Record the commit and CI run in the log.
2. Tick contract gates in the contract itself, not here; then update the summary above.
3. Record failures and skipped tests as well as passes.

## Log

| Date | Commit | Entry |
|---|---|---|
| 2026-12-30 | `42b29aa` | Read-only audit completed. CI green on push and PR runs; local full suite 83 passed, 2 failed. No application changes. |
