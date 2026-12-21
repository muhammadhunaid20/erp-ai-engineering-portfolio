# ERPNext Deployment Template

Use the official Frappe Docker deployment architecture.

When deploying the AI ERPNext 15 app, merge
[`docker-compose.ai-erpnext15.yml`](docker-compose.ai-erpnext15.yml) with the
official Compose file. Build and run the same custom image for backend,
frontend, websocket, scheduler, and both queue workers. Frappe loads installed
apps in every worker process; putting the app only in the backend leaves
background work unable to import it and prepared reports can remain queued.

Example (replace `compose.yaml` with the path to your official Frappe Compose
file):

```bash
docker compose -f compose.yaml -f infrastructure/templates/erpnext/docker-compose.ai-erpnext15.yml build
docker compose -f compose.yaml -f infrastructure/templates/erpnext/docker-compose.ai-erpnext15.yml up -d
```

The app Dockerfile installs the app into the image's Bench Python environment.
Do not copy the app into only a running backend container; rebuild and roll out
the shared image so queue workers and scheduler get the same code.

Required services:
- Backend
- Frontend
- WebSocket
- Scheduler
- Queue workers
- Redis cache and queue
- MariaDB database

Use separate sites, databases, credentials and persistent
storage for each isolated project deployment.
Do not store secrets in Git.
