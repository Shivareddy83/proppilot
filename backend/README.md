# Remo Backend — Foundation

Secure multi-tenant API foundation for Remo — Real Estate Revenue Protection OS. This repository deliberately excludes leads, visits, brokers, bookings, payments, dashboards, production n8n workflows and real third-party integrations.

## Architecture

- FastAPI async API, versioned under `/v1`; OpenAPI at `/docs`.
- PostgreSQL 16 with SQLAlchemy 2.0 async and Alembic.
- Tenant-scoped user and role repositories; authorization derives tenant identity from the verified access token and database user record.
- Argon2id password hashing; short-lived signed access JWTs; opaque refresh tokens stored only as SHA-256 hashes and rotated on use.
- Redis for Celery broker/backend and readiness checks; Celery worker for asynchronous tasks.
- Structured JSON logs, correlation/request IDs, CORS, rate limiting and safe exception responses.
- Mock WhatsApp, AI and voice adapters; no outbound real service calls.

## Data model / ERD

```mermaid
erDiagram
  TENANTS ||--o{ USERS : contains
  TENANTS ||--o{ ROLES : defines
  USERS }o--o{ ROLES : user_roles
  ROLES }o--o{ PERMISSIONS : role_permissions
  TENANTS ||--o{ AUDIT_LOGS : records
  USERS ||--o{ AUDIT_LOGS : acts
  USERS ||--o{ REFRESH_SESSIONS : owns
  USERS ||--o{ ONE_TIME_TOKENS : receives
  TENANTS ||--o{ API_KEYS : issues
  TENANTS ||--o{ IDEMPOTENCY_RECORDS : scopes
```

Tables: `tenants`, `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `refresh_sessions`, `one_time_tokens`, `audit_logs`, `api_keys`, `idempotency_records`. Tenant-owned tables carry `tenant_id`; user email and role name are unique within a tenant. Permissions are globally defined codes assigned to tenant roles.

## Requirements

Python 3.11+ (Docker image uses Python 3.12), Docker Engine and Docker Compose v2.

## Exact local setup (Docker)

```bash
# from the directory containing this project
cp .env.example .env
# Edit .env: set SECRET_KEY to a random value of at least 32 characters.
# Change n8n credentials and N8N_ENCRYPTION_KEY before sharing the environment.
docker compose up -d --build
docker compose exec api alembic upgrade head
curl http://localhost:8001/health
curl http://localhost:8001/ready
```

The Compose database password defaults to a local-only value. For non-local environments set `POSTGRES_PASSWORD` in the shell or deployment secret store and ensure the API `DATABASE_URL` matches. Do not use the sample credentials in production.

## Run without Docker

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
# Set DATABASE_URL to your local PostgreSQL 16 instance and REDIS_URL to local Redis
alembic upgrade head
uvicorn app.main:app --reload
```

Start worker in another terminal: `celery -A app.workers.celery_app.celery worker --loglevel=INFO`.

## Tests

```bash
pip install -e '.[dev]'
pytest
```

Tests use an isolated in-memory SQLite database for fast API-level coverage; production runtime and migrations target PostgreSQL. `/ready` also checks Redis, so it returns 503 when Redis is unavailable.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/ready` | PostgreSQL and Redis readiness |
| POST | `/v1/auth/register` | Create tenant, owner and initial roles |
| POST | `/v1/auth/login` | Authenticate by email + tenant slug |
| POST | `/v1/auth/refresh` | Rotate refresh token |
| POST | `/v1/auth/logout` | Revoke refresh token |
| POST | `/v1/auth/password-reset-request` | Start reset (mock token returned only in MOCK_MODE) |
| POST | `/v1/auth/password-reset-confirm` | Set new password and revoke sessions |
| POST | `/v1/auth/invitation-accept` | Accept one-time invitation and activate account |
| POST | `/v1/tenants` | Create tenant and switch current account to it |
| GET | `/v1/tenants/me` | Read authenticated tenant |
| POST | `/v1/users` | Create inactive invited user record |
| GET | `/v1/users` | List tenant users |
| GET | `/v1/users/{user_id}` | Read tenant user |
| PATCH | `/v1/users/{user_id}` | Update user |
| DELETE | `/v1/users/{user_id}` | Deactivate user |
| POST | `/v1/users/{user_id}/roles` | Assign tenant role |
| POST | `/v1/roles` | Create tenant role |
| GET | `/v1/roles` | List tenant roles |

## Example API calls

```bash
curl -X POST http://localhost:8001/v1/auth/register -H 'Content-Type: application/json' -d '{"tenant_name":"Acme Realty","tenant_slug":"acme-realty","full_name":"Owner Name","email":"owner@example.com","password":"StrongPassword!123"}'

curl -X POST http://localhost:8001/v1/auth/login -H 'Content-Type: application/json' -d '{"email":"owner@example.com","password":"StrongPassword!123","tenant_slug":"acme-realty"}'

# Replace ACCESS_TOKEN with the returned access_token
curl http://localhost:8001/v1/tenants/me -H 'Authorization: Bearer ACCESS_TOKEN'
curl http://localhost:8001/v1/users -H 'Authorization: Bearer ACCESS_TOKEN'
```

## Environment variables

See `.env.example`. Key settings: `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS`, `CORS_ORIGINS`, `RATE_LIMIT_PER_MINUTE`, `MOCK_MODE`, `N8N_ENCRYPTION_KEY`. Secrets must be supplied through environment/secret management, not committed.

## Security notes and limitations

- Tenant is selected at registration and embedded in signed access tokens; endpoints query by authenticated tenant. Never accept a request tenant ID as authorization context.
- User and role lookups include tenant predicates; cross-tenant IDs resolve as 404.
- RBAC is permission-code based and enforced on protected routes. The initial owner receives the bootstrap permissions.
- Refresh tokens are random opaque secrets, hash-stored, expiry checked and one-time rotated.
- Password reset tokens are one-time, expiring and hash-stored. In mock mode the token is returned to facilitate local testing; production delivery is not configured.
- User invitation creates a disabled account with a hashed, expiring, one-time token. In mock mode the token is returned for local testing; production email delivery is not configured.
- API key and idempotency persistence tables are included; an idempotency middleware/critical-write policy is not yet wired because this foundation has no business write modules.
- The rate limiter uses Redis fixed-window counters shared across API replicas. It currently fails open if Redis is unavailable; production deployments should alert on this condition and decide whether sensitive routes must fail closed.
- For stronger isolation, add PostgreSQL row-level security and set tenant context per transaction before production launch. Current protection is enforced at repository/query and service boundaries.
- Audit records cover registration and user lifecycle/role changes; expand event coverage as new sensitive operations are introduced.
- n8n is provisioned only; no workflows are installed.
- `/ready` is a dependency check; `/health` is liveness only.

## Verification

Expected Docker checks: `docker compose ps` shows postgres, redis, api, worker and n8n running/healthy; `curl localhost:8001/health` returns `{"status":"ok","service":"remo-api"}`; `/ready` returns status ready when PostgreSQL and Redis are reachable. Run `docker compose exec api python -m pytest -v --tb=short` for the container test suite. No tests have been executed as part of generating this source bundle; run them in your environment and treat failures as release blockers.
