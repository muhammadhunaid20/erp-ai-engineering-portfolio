.RECIPEPREFIX = >
PYTHON ?= python3
VENV ?= .venv
COMPOSE ?= docker compose
AI_COMPOSE = deployment/ai-services.compose.yaml
MCP_LOCK = ai-platform/mcp/requirements.lock

.PHONY: help venv install test check-python check-mcp-lock check-ai-config test-odoo-runtime bootstrap-ai ai-status ai-logs

help:
> @printf '%s\n' 'Targets: venv install test check-python check-mcp-lock check-ai-config test-odoo-runtime bootstrap-ai ai-status ai-logs'

venv:
> $(PYTHON) -m venv $(VENV)

install: venv
> $(VENV)/bin/python -m pip install --disable-pip-version-check -r requirements-dev.txt

test: install
> $(VENV)/bin/python -m pytest

check-python:
> $(PYTHON) scripts/validate_portability.py

check-mcp-lock:
> $(PYTHON) -m pip install --dry-run --require-hashes -r $(MCP_LOCK)

check-ai-config:
> $(COMPOSE) -f $(AI_COMPOSE) config -q

test-odoo-runtime:
> bash ./scripts/test_odoo_runtime.sh

bootstrap-ai:
> ./deployment/start-ai-services.sh

ai-status:
> $(COMPOSE) -f $(AI_COMPOSE) ps

ai-logs:
> $(COMPOSE) -f $(AI_COMPOSE) logs -f
