# PropPilot AI — Architecture

## Current target

PropPilot is intentionally kept as a **modular monolith**. The existing
product is being evolved rather than replaced.

### Dependency direction

```text
React presentation
      ↓
typed API client
      ↓
FastAPI routes
      ↓
application use cases
      ↓
domain rules
      ↓
infrastructure ports/adapters
      ↓
PostgreSQL / Redis / external providers
```

The current repository contains legacy modules that are being migrated
incrementally. New work must follow the target boundaries instead of
expanding legacy coupling.

## Core boundaries

- **API** — HTTP validation, authentication context, response mapping.
- **Application** — orchestration and use cases.
- **Domain** — business rules and invariants.
- **Infrastructure** — database, queue, SMTP and provider adapters.
- **Frontend features** — user-facing workflows and server-state access.

## Automation

Lead creation persists the lead before dispatching an automation event.
The event is published to Redis when configured. A dedicated worker consumes
the queue and invokes the optional n8n adapter through an infrastructure
boundary.

Long-running automation belongs in the worker; HTTP requests do not wait on
n8n or another external provider.

## Authentication

Signup uses a dynamic recipient email address. SMTP credentials are
server-side configuration. Demo OTP exposure is disabled by default.

## Tenant isolation

Tenant IDs are derived from the authenticated session. Tenant-owned
queries must include the authenticated tenant scope.

## Operational identifiers

Important requests and automation operations carry a correlation ID.
The API returns `X-Correlation-ID` so failures can be traced across
frontend and backend logs.

## Transitional notes

The existing persistence wrapper and schema bootstrap are retained during
this incremental transformation. They are intentionally isolated so that
the next migration can move persistence to SQLAlchemy/Alembic without
rewriting the API surface.

Production deployment should use PostgreSQL and explicit migrations.
SQLite is a local/test fallback only.
