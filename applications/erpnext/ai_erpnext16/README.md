# AI ERPNext 16 App

Native Frappe application for ERPNext 16.

## Features
- AI Workspace DocType for saved prompts and responses.
- Ollama chat API integration.
- Frappe document permission checks.
- Configurable AI provider URL and model.

## Configuration
bench --site frontend set-config ai_erpnext16_ollama_url http://ollama:11434
bench --site frontend set-config ai_erpnext16_model qwen2.5:1.5b

## Installation
bench --site frontend install-app ai_erpnext16

## Security
The initial version does not execute AI-generated SQL or ERP transactions.
Workspace access is controlled through Frappe permissions.

## Global AI Assistant MVP

The app registers a floating Desk assistant on every Desk screen.
The chat endpoint requires an authenticated session and checks read
permission on the current document before passing its context to Ollama.

Configure `ai_erpnext_ollama_url` and `ai_erpnext_ollama_model`
in the site's `site_config.json`. The Ollama service must be reachable
from the ERPNext backend.

This MVP is read-only and does not execute ERP actions. Validate field-level
permissions, provider connectivity, and deployment security before production use.
