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
> python3 -m pytest -q tests
