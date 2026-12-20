# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Identity

**Product Name:** PropMental (`propmental`)
**Target Market:** Indian real estate builders and channel partners (Hyderabad focus)
**Core Differentiator:** Sub-15-second autonomous speed-to-lead via WhatsApp + multilingual AI Voice (Telugu `te-IN`, Hindi `hi-IN`, English `en-IN`) + automated site-visit booking

## Architecture Rules

### Backend (`backend/`)
- **Sole backend core:** `backend/` (extracted from `seew1.zip` / `remo-backend`) — FastAPI + PostgreSQL + Alembic + Celery + RBAC
- **Never use SQLite** — `proppilot.db` and any SQLite references are prohibited
- **Stack:** Python 3.11+, FastAPI (async), PostgreSQL 16, SQLAlchemy 2, Alembic, Pydantic v2, Redis, Celery, Docker Compose, JWT auth

### Frontend (`frontend/`)
- React + TypeScript + Vite
- Nginx config in `infra/`
- n8n webhook in `workflows/`

### Multi-Tenant Isolation (MANDATORY)
- **Every database table** that stores tenant-owned data MUST have a `tenant_id` column
- **Every query** that reads/writes tenant data MUST enforce `tenant_id` derived from the authenticated user's JWT token
- **No client-supplied tenant_id** may grant access — tenant context comes only from verified identity
- Applies to all models: `Project`, `Lead`, `CallLog`, `SiteVisit`, and any future tenant-scoped entities
- Repository layer must automatically inject `tenant_id` filters

### Authentication & Authorization
- JWT tokens contain `tenant_id` and `user_id`
- RBAC: roles (Owner, Admin, Agent) with permissions
- Request validation uses `exc.errors()` API (no raw input in errors)
- Audit trail on sensitive actions

### Database
- Schema changes via Alembic migrations only
- SQLAlchemy 2.0 async patterns
- Repository pattern for data access

### Integrations (Mocked Until Approved)
- `app/integrations/whatsapp.py` — WhatsApp Business API
- `app/integrations/voice.py` — AI Voice (Telugu, Hindi, English)
- `app/integrations/ai.py` — AI/ML services
- All remain mocked until explicitly approved for production

## Development Commands

### Backend
```bash
cd backend

# Run tests (REQUIRED after edits)
pytest

# Run with coverage
pytest --cov=app

# Run specific test
pytest tests/test_foundation.py::test_name -v

# Lint
ruff check .

# Format
ruff format .

# Type check
mypy app

# Run migrations
alembic upgrade head

# Create migration
alembic revision --autogenerate -m "description"

# Start dev server (via Docker)
docker compose up --build

# Or locally
uvicorn app.main:app --reload --port 8001
```

### Frontend
```bash
cd frontend

# Install deps
npm install

# Build (REQUIRED after edits)
npm run build

# Dev server
npm run dev

# Lint
npm run lint

# Type check
npm run typecheck

# Test
npm run test
```

## Verification Rules (MANDATORY)

**After ANY code edit, you MUST run:**
1. `pytest` inside `backend/` — confirms backend tests pass
2. `npm run build` inside `frontend/` — confirms frontend builds without errors

Do not claim completion without both passing.

## Key Files

| File | Purpose |
|------|---------|
| `backend/MASTER_PROMPT.md` | Foundation scope & engineering rules |
| `backend/FOUNDATION_FIXES.md` | Recent fixes & verification status |
| `backend/app/core/config.py` | Pydantic v2 settings |
| `backend/app/core/security.py` | JWT, password hashing, tenant extraction |
| `backend/app/db/session.py` | Async session, tenant-scoped queries |
| `backend/app/api/deps.py` | FastAPI dependencies (auth, tenant, DB) |
| `backend/app/models/entities.py` | SQLAlchemy models (must have tenant_id) |
| `backend/app/repositories/base.py` | Base repository with tenant scoping |
| `backend/app/services/auth.py` | Auth service, role/permission checks |
| `backend/app/services/audit.py` | Audit trail |
| `backend/app/workers/celery_app.py` | Celery config |
| `backend/app/workers/tasks.py` | Background tasks |
| `backend/alembic/versions/` | Migration scripts |
| `frontend/src/services/api/` | API clients |
| `frontend/src/pages/` | Page components |
| `frontend/src/components/` | Shared components |

## Testing

### Backend Tests (`backend/tests/`)
- `test_foundation.py` — Foundation integration tests
- Run inside Docker for full integration (aiosqlite not available locally)

### Frontend Tests (`frontend/src/test/`)
- Vitest + React Testing Library
- `App.test.tsx` — App component tests

## Docker

```bash
# Backend (port 8001 to avoid conflict with RCAA on 8000)
cd backend && docker compose up --build

# Frontend
cd frontend && docker build -t propmental-frontend .
```

## Environment

- `.env.example` in both `backend/` and `frontend/` — copy to `.env` and fill secrets
- Secrets injected from environment/secret manager (never in code)
- Docker Compose host mapping: `8001:8000` for backend

## Coding Standards

- Python: Ruff for lint/format, mypy for types, SQLAlchemy 2.0 async
- TypeScript: ESLint + Prettier, strict mode
- All new models require `tenant_id` column and index
- All new API endpoints require auth dependency and tenant scoping
- Audit log on: user create/update/delete, role changes, tenant settings, lead assignment, site visit booking, payment events

## Prohibited Patterns

- ❌ Direct `tenant_id` from request body/query params
- ❌ Raw SQL without tenant scoping
- ❌ SQLite for any environment
- ❌ Hardcoded secrets
- ❌ Skipping Alembic for schema changes
- ❌ Unscoped repository queries
- ❌ Missing audit on sensitive actions