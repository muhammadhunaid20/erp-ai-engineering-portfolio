# AI App Odoo 20

How it is designed, secured and tested: [engineering guide](../../../docs/ai-odoo20/README.md).

A development-beta AI assistant addon for an existing Odoo 20 installation. It extends Odoo; it does not replace, provision, or distribute the ERP platform.

## Compatibility and prerequisites

- Target: Odoo 20.
- Current documented implementation targets Odoo Community. Enterprise compatibility must be validated separately.
- An existing Odoo 20 instance and administrator access to install addons.
- One reachable AI provider: Ollama, OpenAI, or Anthropic.
- For the pgvector RAG path, the target PostgreSQL database must have the schema from `ai-platform/mcp/migrations/001_knowledge_and_audit.sql`, and Ollama must have `nomic-embed-text` available.

## Install into an existing Odoo 20 instance

1. Clone this repository on the deployment machine or download the source archive.
2. Add the repository's `applications/odoo` directory to the existing Odoo `addons_path`.
3. Confirm `applications/odoo/ai_odoo20/__manifest__.py` is readable by the Odoo service account.
4. Restart the existing Odoo service using its normal deployment procedure.
5. Sign in as an Odoo administrator, enable Developer Mode, open **Apps**, and choose **Update Apps List**.
6. Search for **AI Odoo 20 App** and install it.

For containerized installations, mount only the addon directory (or the parent addon directory) into the existing Odoo container and ensure the mount is included in `addons_path`. Do not replace the existing Odoo image, database, volumes, or Compose project.

The optional repository development harness is documented in [deployment/README.md](../../../deployment/README.md); it is not required for installation into an existing Odoo instance.

## Configure an AI provider

Open **AI Odoo 20 App → AI Setup** as an Odoo system administrator. Select a provider, confirm the model and endpoint, enter an API key for a cloud provider, and select **Test Connection**.

The test sends a real inference request and expects a non-empty response. **Test Connection** saves the tested values only after success; Odoo's standard **Save** button stores them without a test. The API key field is write-only: a stored key is never sent back to the browser, it is deleted when the provider or endpoint changes, and it is withheld if they are changed outside this form. A real request may consume quota or incur a provider charge.

| Provider | Documented default model | Endpoint |
|---|---|---|
| Ollama | `qwen2.5:1.5b` | `http://ollama:11434` |
| OpenAI | `gpt-4.1-mini` | `https://api.openai.com/v1` |
| Anthropic | `claude-sonnet-4-5` | `https://api.anthropic.com` |

The endpoint must be reachable from the Odoo server/container. In Docker, `localhost` refers to the Odoo container itself. The Ollama hostname works only when the ERP backend and Ollama share a reachable network.

## RAG and MCP

The Odoo RAG helper uses the knowledge schema in `ai-platform/mcp/migrations/001_knowledge_and_audit.sql`. Apply the migration to the intended database using a database administrator and the documented deployment procedure. Keep the embedding model dimension aligned with the SQL vector column (768 by default).

The separate MCP knowledge service is documented in [ai-platform/mcp/README.md](../../../ai-platform/mcp/README.md). It uses stdio transport and is not a public network service. MCP ERP-record reads intentionally fail closed until verified delegated identity and Odoo ACL/record-rule context are available.

## Current implementation

- Floating chatbot launcher and panel registered in the backend main-components registry.
- Authenticated chat and history JSON-RPC endpoints; the history endpoint never elevates privileges.
- Completed chat turns persisted in the private workspace model.
- Chat turns are grouped into per-user, per-company conversations; the latest conversation resumes on open, users can browse and resume recent conversations, start a new conversation, and delete the selected conversation. Conversation lists and message history are bounded and disclose when older entries are omitted.
- Chat, history-read, provider-error, and conversation-deletion decisions write payload-free audit events with actor, active company, project, action, decision, reason code, request ID, and optional conversation ID. Audit records are read-only and readable only by system administrators. Provider connection tests and rejected model outputs are also audited without prompts, answers, or credentials. Model responses are bounded to 12,000 characters, and explicit source citations must match a retrieved source/chunk pair before a turn is stored. Each statement is then compared with one record or document sentence: unsupported sentences are removed, contradictions are rejected, and an answer that cannot be verified is replaced by the evidence itself ([details and limits](../../../docs/ai-odoo20/SECURITY.md#output-validation)).
- Inventory valuation diagnostics use Odoo 20's move-based stock accounting model. They inspect a bounded sample of completed, real-time-valued stock moves using the authenticated user's ORM access and Odoo's own valuation-accounting eligibility check. They identify expected-but-missing journal entries and linked journal entries that are not posted; they do not calculate monetary balances, modify records, or claim a complete reconciliation.
- When the optional OCA `queue_job` module is installed, system administrators can inspect failed and long-running jobs for the active company. Queue diagnostics are read-only and never retry, cancel, or modify jobs.

- System administrators can also ask about scheduled actions that keep failing or are overdue. This check is read-only and database-wide.
- A question about a live balance or stock level never searches documents, even if it names one. Documents are not a source of current figures.
- AI Workspace and chatbot interface/backend endpoint.
- Administrator-only AI Setup screen.
- Provider selection, model, endpoint, and API-key configuration.
- Ollama, OpenAI, and Anthropic provider adapters.
- Server-side connection test that verifies generated output.
- Chat retrieval uses the authenticated user's Odoo ORM environment without elevating business-record access with `sudo`.
- Chatbot augments authorized ERP context with relevant pgvector knowledge chunks using Ollama embeddings.

## Security notes and known limitations

- The API key is stored in a server-side model that no user, administrators included, can read over RPC. It is still plain text in PostgreSQL and therefore in backups; this addon does not provide an encrypted secrets vault.
- Restrict system-administrator access and protect database backups.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- Apply the shared knowledge migration using a database administrator/owner, not the Odoo application login. The Odoo database role must be non-superuser, have no `BYPASSRLS`, and must not own `ai_knowledge_chunks`; grant it `SELECT` only on that table. MCP must use a separate non-owner login with only the privileges needed for knowledge retrieval and approved ingestion. If the Odoo database login is a superuser, has `BYPASSRLS`, or owns the knowledge table, PostgreSQL RLS does not protect this path; the explicit project/company SQL filters remain in place but are not a substitute for role separation.
- Validate model/field allowlists, record rules, and multi-company behavior with representative non-admin users.
- Completed chatbot turns are persisted in private AI workspace records grouped by a conversation UUID. The latest conversation resumes on open; users can start a new conversation or delete the current conversation. Deletion uses the authenticated user's normal ORM permissions and removes the selected conversation's stored turns. There is no automatic age-based expiry in this beta; records remain until a user deletes the conversation or an administrator removes workspace records under the organization's retention policy. Audit metadata is stored separately without prompts, answers, or credentials.
- Responses are non-streaming. The chatbot stores prompts and generated responses in the Odoo database; apply the organization's retention, backup, and privacy policies.
- CI applies the RAG schema as a separate database administrator and verifies RLS with a non-owner MCP role, including cross-company, cross-project, approved-shared and audit isolation. Production database credentials and role grants still need to be configured and verified in the target deployment. The disposable Odoo 20 runtime job also exercises in-place addon upgrade, uninstall, and clean reinstall; uninstall removes addon-owned workspace/audit records, so back up the ERP database before removing the addon. The shared RAG schema is external to the addon and is verified to remain present. The same CI job creates a PostgreSQL custom-format backup, restores it into a separate rollback database, and verifies that pre-upgrade workspace data and the shared RAG schema are recoverable.
- Production readiness and Enterprise compatibility are not certified.

## Browser smoke test

A non-destructive Playwright smoke harness is provided for the floating assistant. It checks the launcher and dialog on each configured backend path, accessible composer/log controls, keyboard focus, Escape-to-close behavior, and layout bounds at a 375px viewport. Loading, answer, empty, error and history-failure states use responses intercepted in the browser, so no chat message reaches Odoo or a provider and no ERP record changes.

This is an **optional developer/CI test tool**, not an AI Odoo 20 runtime dependency. Odoo addon users do not install Playwright, Chromium, or browser shared libraries. Keep the browser outside the Odoo container.

On Ubuntu/WSL, use a dedicated virtual environment and let Playwright install the OS libraries it needs:

```bash
python3 -m venv "$HOME/.venvs/odoo20-browser"
"$HOME/.venvs/odoo20-browser/bin/python" -m pip install -r requirements-browser.txt
"$HOME/.venvs/odoo20-browser/bin/python" -m playwright install chromium
"$HOME/.venvs/odoo20-browser/bin/python" -m playwright install-deps chromium
```

The last command installs Chromium's Linux shared-library prerequisites through the OS package manager and may prompt for sudo. These packages belong to the developer's Ubuntu/WSL environment (or the CI runner), never to the production Odoo application container.

Set credentials in the private shell environment (never commit them or paste them into chat), then run:

```bash
export ODOO20_BROWSER_URL="http://localhost:8069"
export ODOO20_BROWSER_LOGIN="your-non-admin-test-user"
read -s ODOO20_BROWSER_PASSWORD
export ODOO20_BROWSER_PASSWORD
$HOME/.venvs/odoo20-browser/bin/python scripts/test_odoo20_browser.py
unset ODOO20_BROWSER_PASSWORD
```

Optionally set `ODOO20_BROWSER_PATHS` to comma-separated same-origin backend paths, for example `/web,/odoo/moves-analysis`. Use a dedicated non-production internal user with the addon installed. The script performs UI-only checks and does not verify provider inference, ACL correctness, or production deployment configuration. Browser results must be saved as release evidence after execution.

## Local authenticated chatbot regression loop

From the repository root, use the dedicated non-production Odoo 20 database and a least-privilege internal test user:

```bash
read -r -p "Odoo database: " ODOO_DB
read -r -p "Odoo login: " ODOO_LOGIN
read -r -s -p "Odoo password: " ODOO_PASSWORD; echo
export ODOO_DB ODOO_LOGIN ODOO_PASSWORD
python3 deployment/scripts/odoo20_chat_loop.py
unset ODOO_PASSWORD
```

The runner authenticates through Odoo JSON-RPC and tests greeting latency, active-company/access context, reporting-date limitations, and safe Trial Balance versus Stock Balance handling. It appends responses to `odoo20-chat-results.jsonl`; treat that file as confidential and never commit it. It does not prove ACL/record-rule isolation or live RAG relevance; those require the dedicated evaluation fixtures and multi-user tests.

## Milestone 1 scope boundaries

- This adapter targets Odoo 20 Community. Enterprise-specific modules and behavior are not certified.
- Payroll, payslip, wage, and salary queries are explicitly out of scope. The Community adapter does not query or infer Enterprise Payroll data.
- A complete Trial Balance versus Stock Balance/Inventory Valuation reconciliation is not claimed. The assistant must not calculate totals from bounded ORM samples; it returns a clear limitation until complete, comparable report-engine results are available.
- Greetings and these known out-of-scope intents use deterministic responses; ordinary operational questions do not invoke RAG embeddings unless they are knowledge/documentation questions.
- Inventory diagnostics are bounded, read-only review candidates. They do not post, repair, or reconcile accounting entries.

## Verification

CI installs this addon into a disposable Odoo 20 database, runs its framework tests, upgrades, uninstalls and restores it, and runs the browser check as a non-admin user. A separate workflow runs the live evaluation with a small local Ollama model and synthetic data. Neither replaces acceptance by your own users on your own deployment. Results are in [the evidence report](../../../docs/milestone-1-evidence.md).

## Status

**Development beta.** Provider setup and a real inference connection test have been exercised in an Odoo 20 test environment. Retrieval and isolation are checked by the live evaluation on synthetic data only; OpenAI and Anthropic have not been tested against their live services. Small local models can still give weak or wrong answers, so verify important results. Test on a non-production database before wider use.
