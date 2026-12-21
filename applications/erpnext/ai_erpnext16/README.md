# AI ERP Application — ERPNext 16 adapter

A reusable, native Frappe application that adds an AI Workspace and a floating AI assistant to the ERPNext Desk.

## Features

- AI Workspace DocType for saving prompts and generated responses.
- Floating assistant available throughout Desk.
- Current Form route detection and server-side document read-permission checks.
- Ollama-compatible chat provider.
- Configurable provider URL and model.
- Guest requests rejected; AI-generated responses do not execute ERP actions.
- Python standard-library HTTP integration; no additional runtime HTTP package required.

## Requirements

- Frappe Framework 16 / ERPNext 16.
- An accessible Ollama-compatible `/api/chat` endpoint.
- A model installed and available at the configured provider.

## Install

```bash
bench get-app ai_erpnext16 <repository-url>
bench --site <site-name> install-app ai_erpnext16
bench --site <site-name> migrate
bench build --app ai_erpnext16
bench --site <site-name> clear-cache
```

Restart the site's web and worker processes after deployment if required by your hosting setup.
The runtime Docker image tested locally did not include Node, so `bench build`
could link this adapter's plain JS/CSS but exited when it tried to compile other
assets. Production images that omit Node must include the linked app assets from
their image build; installing the Python app alone does not guarantee the Desk
chat button asset is served.

## Configure

Set the URL reachable **from the ERPNext backend process**, not necessarily from the user's browser:

```bash
bench --site <site-name> set-config ai_erpnext16_ollama_url http://ollama:11434
bench --site <site-name> set-config ai_erpnext16_model qwen2.5:1.5b
bench --site <site-name> clear-cache
```

For a host-based Ollama service, use the backend container/host's reachable address instead of assuming `localhost` works.

## Use

1. Sign in to ERPNext Desk.
2. Open the floating **AI** button.
3. Ask a question.
4. On a Form screen, the assistant sends the current DocType and document name to the server.
5. Open **AI Workspace** to save a prompt and generate a response.

The AI Workspace is restricted to System Manager by the included DocType permissions. Adjust role permissions deliberately if other roles should use it.

## Security and limitations

- Guest access is rejected.
- The current-document endpoint checks document read permission and queries the record identifier through `frappe.get_list`.
- To avoid leaking protected business fields, the current implementation sends the document identity only, not the full document contents.
- The assistant must not be treated as a substitute for ERPNext's permission controls.
- It does not run SQL, create transactions, or modify ERP records.
- Do not expose an unauthenticated Ollama endpoint to the public internet.
- Validate permissions, provider connectivity, and deployment configuration in a test site before production use.

## Configuration keys

| Key | Default |
|---|---|
| `ai_erpnext16_ollama_url` | `http://ollama:11434` |
| `ai_erpnext16_model` | `qwen2.5:1.5b` |

Legacy keys `ai_erpnext_ollama_url` and `ai_erpnext_ollama_model` are also accepted.

## Development

```bash
python -m compileall ai_erpnext16
```

License: MIT

## Status: alpha (v0.1.0-alpha)

**Live checks (2026-12-21):** Frappe 16.67.1 / ERPNext 16.64.0; app 0.1.0
installed; authenticated chat API returned a local Ollama response; read-only
Demo company stock/GL reconciliation returned `MATCH` for 2026-2027; workspace
permissions are System Manager only. The local frontend site is named `frontend`,
so its configured host works but `localhost:8080` returns 404 without a matching
site host configuration.
**Not tested:** clean install, upgrade/uninstall lifecycle, non-admin permission
behavior, browser rendering, and provider-down behavior after the current update.
