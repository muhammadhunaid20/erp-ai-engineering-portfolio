# ERPNext Deployment Template

Use the official Frappe Docker deployment architecture.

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
