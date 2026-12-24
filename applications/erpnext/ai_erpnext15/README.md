# AI App ERPNext v15

A native Frappe application foundation that adds an AI Workspace and a floating assistant to the ERPNext Desk.

## Compatibility and requirements

- ERPNext 15 with Frappe Framework 15.
- A reachable Ollama-compatible `/api/chat` endpoint.
- A model already pulled and available at that provider.
- Bench access to install the app into a test site.

## Install

The app source is nested in this monorepo. From the repository root, copy or link the app directory into the target bench's `apps/ai_erpnext15` directory, then install its Python package in the bench environment:

```bash
# From the repository root; replace the path with your actual bench directory.
cp -a applications/erpnext/ai_erpnext15 /path/to/frappe-bench/apps/ai_erpnext15
cd /path/to/frappe-bench
./env/bin/pip install -e apps/ai_erpnext15
bench --site <site-name> install-app ai_erpnext15
bench --site <site-name> migrate
bench build --app ai_erpnext15
bench --site <site-name> clear-cache
```

Restart the relevant web and worker processes using the deployment's normal process manager.

## Configure Ollama

Set an endpoint reachable from the ERPNext backend process (not necessarily from the user's browser):

```bash
bench --site <site-name> set-config ai_erpnext15_ollama_url http://ollama:11434
bench --site <site-name> set-config ai_erpnext15_model qwen2.5:1.5b
bench --site <site-name> clear-cache
```

Use the actual service address for your environment. Do not assume `localhost` works from inside a container.

## Use

1. Sign in to ERPNext Desk.
2. Open the floating **AI** button and ask a question.
3. On a Form route, the assistant passes the current DocType and document name to the server.
4. Open **AI Workspace** to save a prompt and response.

The AI Workspace DocType is restricted to the System Manager role by the included permissions. Review and deliberately configure role permissions before enabling it for other roles.

## Current implementation

- AI Workspace DocType for prompts and generated responses.
- Desk assistant assets intended to load throughout Desk.
- Ollama-compatible chat provider configured through site configuration.
- Guest requests rejected.
- Current-document endpoint checks read permission and queries record identity through `frappe.get_list`.
- Current implementation sends document identity rather than unrestricted document contents.
- AI responses do not execute ERP actions.

## Security and limitations

- Permission checks must be maintained for every future retrieval path; do not use unrestricted `frappe.get_all` or privileged SQL for user-facing business records.
- The assistant does not run SQL, create transactions, or modify ERP records.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- A native multi-provider setup screen, OpenAI/Anthropic adapters, full RAG, MCP, audit/evaluation framework, and comprehensive permission matrix are not established by the current implementation.
- Validate install, upgrade, provider failure, and permissions on a disposable ERPNext 15 site before production consideration.

## Status

**Alpha — v0.1.0-alpha.** The repository README records app installation, workspace creation, guest rejection, provider-down error handling, and record creation checks. Live LLM inference and the broader roadmap still require validation.

License: MIT.
