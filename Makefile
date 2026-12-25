.RECIPEPREFIX = >
PYTHON ?= python3
COMPOSE ?= docker compose
ODOO_COMPOSE = deployment/compose.yaml
AI_COMPOSE = deployment/ai-services.compose.yaml

.PHONY: help check env-check test syntax ai-up ai-down app-test-up app-test-down
help:
> @printf '%s\n' 'Targets: check env-check test syntax ai-up ai-down app-test-up app-test-down'

check:
> $(COMPOSE) -f $(AI_COMPOSE) config -q
> $(COMPOSE) --env-file deployment/.env -f $(ODOO_COMPOSE) config -q

env-check:
> @test -f deployment/.env || (echo 'Create deployment/.env from deployment/.env.example'; exit 1)
> @grep -q '^POSTGRES_PASSWORD=.' deployment/.env || (echo 'POSTGRES_PASSWORD is empty'; exit 1)

# Starts shared AI infrastructure only; does not provision an ERP.
ai-up:
> ./deployment/start-ai-services.sh

ai-down:
> $(COMPOSE) -f $(AI_COMPOSE) down

# Optional disposable integration-test host only.
app-test-up: env-check
> $(COMPOSE) --env-file deployment/.env -f $(ODOO_COMPOSE) up -d

app-test-down:
> $(COMPOSE) --env-file deployment/.env -f $(ODOO_COMPOSE) down

test:
> $(PYTHON) -m pytest -q

syntax:
> $(PYTHON) -m compileall -q ai-platform applications tests
