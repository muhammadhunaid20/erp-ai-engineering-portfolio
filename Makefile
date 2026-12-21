.RECIPEPREFIX = >
ODOO = infrastructure/templates/odoo/docker-compose.yml
up:
> docker compose -f $(ODOO) up -d
down:
> docker compose -f $(ODOO) down
logs:
> docker compose -f $(ODOO) logs -f
ps:
> docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
check:
> docker compose -f $(ODOO) config -q --no-interpolate
test:
> .venv/bin/python -m pytest -q tests
ADDON_SRC = applications/odoo/ai_odoo20
ADDON_DST = infrastructure/templates/odoo/custom-addons/ai_odoo20
sync-addon:
> rm -rf $(ADDON_DST) && cp -r $(ADDON_SRC) $(ADDON_DST) && find $(ADDON_DST) -name __pycache__ -prune -exec rm -rf {} +
