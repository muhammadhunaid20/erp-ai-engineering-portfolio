.RECIPEPREFIX = >
PYTHON ?= python3
VENV ?= .venv
COMPOSE ?= docker compose
ENV_FILE ?= deployment/.env
AI_COMPOSE = deployment/ai-services.compose.yaml
ODOO_COMPOSE = deployment/compose.yaml

.PHONY: help venv install test test-unit check-python check-ai-config bootstrap-ai ai-status ai-logs

help:
> @printf '%s\n' 'Targets: venv install test check-python check-ai-config bootstrap-ai ai-status ai-logs'

venv:
> $(PYTHON) -m venv $(VENV)

install:
> $(VENV)/bin/python -m pip install --upgrade pip
> $(VENV)/bin/python -m pip install -e '.[test]'

test:
> $(VENV)/bin/python -m pytest

check-python:
> $(VENV)/bin/python scripts/validate_portability.py

check-ai-config:
> $(COMPOSE) -f $(AI_COMPOSE) config -q

bootstrap-ai:
> ./deployment/start-ai-services.sh

ai-status:
> $(COMPOSE) -f $(AI_COMPOSE) ps

ai-logs:
> $(COMPOSE) -f $(AI_COMPOSE) logs -f
