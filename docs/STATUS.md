# Project status — 2027-01-01

## Milestone 1 — AI Odoo 20 only

**Not accepted; not ready to merge.** Draft PR #18, addon `20.0.1.14.0`.

| Area | Status |
|---|---|
| Contract gates | 38 of 39 verified. Open: D5, output validation, now checked per statement |
| Automated tests, disposable Odoo 20 runtime, browser | Passed in CI and locally |
| Live evaluation | 17 of 17 cases with the local `qwen2.5:1.5b` model and synthetic data |
| Acceptance by target users | **Open** |
| Live OpenAI and Anthropic calls | **Never run** |
| MCP ERP-record tools | Disabled by design |

Details: [evidence report](milestone-1-evidence.md), [traceability matrix](milestone-1/TRACEABILITY.md),
[progress tracker](milestone-1/PROGRESS.md), [engineering guide](ai-odoo20/README.md).

## Explicit Milestone 1 exclusions

- AI Odoo 19
- AI ERPNext 15
- AI ERPNext 16
- Odoo Enterprise-specific certification
- Complete Trial Balance versus Stock Balance / Inventory Valuation reconciliation
- Payroll and salary data

CI is not target-instance or production acceptance.
