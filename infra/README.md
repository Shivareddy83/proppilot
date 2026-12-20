# PropPilot production infrastructure

`docker-compose.yml` provides the local production-shaped stack:

- PostgreSQL 17
- Redis 7
- n8n
- FastAPI backend
- Nginx-served React frontend with `/api` reverse proxy

The application currently uses its SQLite persistence layer for local compatibility. `DATABASE_URL`, Redis and n8n are exposed/configured by Compose so the next persistence migration can be switched without changing client-side API contracts. Do not claim PostgreSQL persistence is active until the DB adapter/migrations are enabled and verified against the running PostgreSQL service.
