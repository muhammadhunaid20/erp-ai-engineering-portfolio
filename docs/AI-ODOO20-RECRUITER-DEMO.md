# AI Odoo 20 — Recruiter Demo Guide

## What this milestone demonstrates

AI Odoo 20 is an addon for an existing Odoo 20 Community installation. The demonstration focuses on an in-context assistant, provider configuration, authenticated ERP context, conversation history, project/company-scoped knowledge retrieval, and security-aware refusal behavior.

This is a development-beta portfolio demonstration, not a production-certification claim.

## Five-to-seven-minute walkthrough

1. **Show the ERP context (30–45 seconds).** Sign in as a normal internal Odoo user and open a familiar backend screen. Point out that the assistant is available inside the ERP rather than in a separate AI-only application.
2. **Open the assistant (30 seconds).** Show the floating launcher, responsive panel, keyboard focus, conversation history, and new-conversation control.
3. **Show provider configuration (45–60 seconds).** As an administrator, open AI Setup and show the selected provider, model, endpoint, and successful connection test. For the local demo, use the already configured Ollama provider. Do not reveal API keys or credentials.
4. **Ask an authorized operational question (60–90 seconds).** Use a question grounded in records visible to the demo user. Explain that the server builds context through the authenticated Odoo environment and allowlisted fields; it does not use administrator elevation to read business records.
5. **Show knowledge retrieval (60–90 seconds).** Ask about a seeded, approved policy document. Show the cited source/chunk in the answer and explain that the knowledge search is scoped by project/company policy.
6. **Show a safe refusal (45–60 seconds).** Ask for payroll or another out-of-scope/restricted item. The Community adapter should refuse rather than infer or disclose protected information. As an administrator, open the audit view and show the recorded decision without any prompt text.
7. **Close with engineering evidence (45–60 seconds).** Show the CI workflow, addon tests, RLS checks, and browser smoke-test report. Distinguish automated disposable-environment evidence from target-instance acceptance.

## Suggested demo environment

- Odoo 20 Community with the AI Odoo 20 addon installed.
- One normal internal demo user with least-privilege access and the intended active company.
- One administrator account for provider configuration only.
- Ollama reachable from the Odoo backend, with the configured chat and embedding models already available.
- Synthetic approved knowledge content only. Do not use real employee, payroll, customer, or confidential business data.

## Claims supported by current automated evidence

- Addon installation, upgrade, uninstall/reinstall, and backup/restore checks in a disposable Odoo 20 runtime.
- Automated Odoo tests, including HTTP requests, for private conversations, company switching, field and record rules, a write-only provider key, and valuation diagnostics on real stock moves.
- PostgreSQL RAG schema and forced-row-level-security checks using restricted database roles.
- Provider adapter unit tests for Ollama, OpenAI, and Anthropic success/error handling.
- Playwright checks in CI on the home page, a list, a form and two reports, at desktop and 375px mobile widths.
- A live evaluation with the local `qwen2.5:1.5b` model on a disposable Odoo with synthetic data. See the [evidence report](milestone-1-evidence.md) for the result and its limits.
- Target WSL evidence supplied for backup-first restricted runtime-role provisioning, live Ollama chat inference, 768-dimensional embeddings, and a successful non-admin Playwright browser run on desktop and 375px mobile.

## Important boundaries

- Target WSL Playwright browser acceptance passed on 2026-12-30 against `odoo20_ai_test` using a non-admin internal user. The test covered the assistant launcher, dialog, composer focus, conversation history, keyboard dismissal/focus restoration, and mobile viewport bounds. It did not send chat messages or mutate ERP records.
- The evaluation uses fixed rules, one small model and synthetic data. It is not a measure of general answer quality, and small models can still give weak or wrong answers.
- Acceptance by representative users on the target deployment is still open.
- Live OpenAI and Anthropic endpoints have not been accepted; unit tests are not live-provider verification.
- MCP ERP-record tools remain disabled pending verified delegated identity and native Odoo authorization.
- Payroll, complete Trial Balance versus Stock Balance reconciliation, Odoo Enterprise certification, and the other ERP adapters are outside this milestone.

## Demo hygiene

- Never put credentials, API keys, session cookies, production records, or evaluation sentinels in screenshots, terminal recordings, commits, or chat messages.
- Use a dedicated non-admin demo user for normal assistant interactions.
- Keep the administrator login for configuration tasks only.
- Use synthetic records and an isolated database for evaluation.
- Do not describe a CI test as a production penetration test or a target-instance acceptance test.
