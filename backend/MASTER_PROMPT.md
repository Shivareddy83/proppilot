# Remo — Backend Foundation Scope

Product: Remo — Real Estate Revenue Protection OS. Promise: recover paid leads, protect broker commissions, increase site visits and collect payments faster.

This repository implements only shared backend foundations: async FastAPI, Python 3.11+, PostgreSQL 16, SQLAlchemy 2, Alembic, Pydantic v2 settings, Redis, Celery, Docker Compose, JWT auth, tenant scoping, RBAC, audit trail, health/readiness, JSON request-correlated logging, safe errors, CORS, rate limiting, tests and mock adapters.

Explicitly out of scope: leads, visits, brokers, bookings, payments, dashboards, production n8n workflows and live WhatsApp/AI/voice integrations. Do not add these until the foundation is reviewed and accepted.

Engineering rules: tenant context must be derived from verified identity; all tenant-owned reads/writes must be scoped; no client-supplied tenant ID may grant access; sensitive actions must be audited; schema changes must use Alembic; secrets must be injected from environment/secret manager; integrations remain mocked until explicitly approved.
