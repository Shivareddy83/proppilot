# Security Audit Report - PropMental / PropPilot AI Voice Agent

**Date:** 2026-12-31  
**Branch:** chore/repository-cleanup (commit be86604)  
**Auditor:** Phase 2 READ-ONLY Security Review  
**Status:** Complete - Awaiting approval for fixes

---

## Executive Summary

This security audit covers the PropMental multi-tenant real estate SaaS platform (backend only). The audit was conducted in READ-ONLY mode as per Phase 2 requirements. **No code modifications were made during this audit.**

### Overall Risk Rating: **MEDIUM**

| Category | Critical | High | Medium | Low | Info |
|----------|----------|------|--------|-----|------|
| Authentication & Authorization | 0 | 2 | 3 | 1 | 0 |
| Multi-Tenant Isolation | 0 | 1 | 2 | 0 | 0 |
| API Security | 0 | 0 | 2 | 2 | 0 |
| Dependency Vulnerabilities | 0 | 2 | 3 | 5 | 0 |
| Secrets Management | 0 | 1 | 1 | 1 | 0 |
| Data Protection | 0 | 0 | 2 | 1 | 0 |
| Infrastructure/Config | 0 | 0 | 2 | 2 | 1 |
| **TOTAL** | **0** | **6** | **15** | **12** | **1** |

### Production Readiness Verdict: **NOT READY**

Critical and High severity findings must be addressed before production deployment.

---

## 1. Authentication & Authorization Findings

### HIGH: JWT Secret Key Validation Too Lenient
**File:** `app/core/config.py` (line 55-60)
```python
@field_validator("secret_key")
@classmethod
def _validate_secret_key(cls, v: str) -> str:
    if len(v) < 32:
        raise ValueError("secret_key must be at least 32 characters")
    return v
```
**Issue:** The validator only checks length ≥ 32 characters. It does **not** validate:
- Entropy/complexity requirements
- Prevention of common/default secrets
- Key rotation capability
- Separate signing vs encryption keys

**Impact:** Weak JWT secrets could allow token forgery.

**Recommendation:** Enforce minimum entropy (mixed case, numbers, symbols), reject known weak patterns, implement key rotation via `token_version` (already present in User model).

---

### HIGH: Refresh Token Rotation Has Race Condition Window
**File:** `app/services/auth.py` (lines 115-140)
```python
async def rotate_refresh(self, db, old_refresh_token: str, request_id=None):
    # ... fetches session ...
    # Deletes old session
    await db.delete(session)
    # Creates new session
    new_session = RefreshSession(...)
    db.add(new_session)
    await db.commit()
```
**Issue:** Between `DELETE` and `INSERT`, if request fails or times out, the user loses their refresh token but no new one is created. Also, concurrent requests with same refresh token could both pass the `used_at` check before either commits.

**Impact:** Token replay attacks possible; users locked out on rotation failure.

**Recommendation:** Use single atomic UPSERT/UPDATE with `token_version` increment, or implement optimistic locking with `SELECT FOR UPDATE` (already used in `revoke_refresh`).

---

### MEDIUM: Password Reset Tokens Have No Rate Limiting
**File:** `app/services/auth.py` (lines 155-190)
- `request_password_reset`: Creates `OneTimeToken` with `purpose="password_reset"` (expires in `settings.password_reset_hours` default 1 hour)
- `reset_password`: Validates token but **no rate limiting** on attempts

**Impact:** Brute force on password reset tokens; enumeration of valid emails via timing.

**Recommendation:** Add rate limiting per email/IP; implement constant-time token validation.

---

### MEDIUM: OTP Sent in Plaintext Response (Dev Mode)
**File:** `app/services/auth.py` (lines 215-240)
```python
async def send_otp_via_email(self, email: str, purpose: str, db, tenant_id, request_id=None):
    # ...
    if settings.mock_mode:
        return otp_code  # Returns plaintext OTP in API response!
```
**Issue:** When `mock_mode=True` (default in config), OTP is returned in plaintext in the HTTP response body.

**Impact:** OTP exposure in logs, browser dev tools, proxy logs.

**Recommendation:** Never return OTP in response, even in mock mode. Log to test output instead.

---

### MEDIUM: Invitation Token Also Exposed in Mock Mode
**File:** `app/api/users.py` (line 31)
```python
if settings.mock_mode: result["mock_invitation_token"] = invite_token
```
**Issue:** Plaintext invitation token returned in user creation response.

**Recommendation:** Remove or restrict to test environment only with env var check.

---

### LOW: Missing Token Revocation on Password Change
**File:** `app/services/auth.py` - `reset_password` method
**Issue:** After successful password reset, existing refresh tokens are not revoked.

**Recommendation:** Increment `user.token_version` on password change to invalidate all sessions.

---

## 2. Multi-Tenant Isolation Findings

### HIGH: Celery Tasks Use Sync Session Without Tenant Enforcement
**File:** `app/workers/tasks.py`
```python
from sqlmodel import Session, select
# ...
with Session(engine) as session:  # Sync session!
    project = session.get(Project, project_id)
    # No tenant_id validation on project!
```
**Issue:** Celery tasks use synchronous `Session` (not `AsyncSession`), bypassing the repository pattern that enforces tenant scoping. The `speed_to_lead_check` task accepts `tenant_id` parameter but **does not validate** that the project/lead belongs to that tenant.

**Impact:** Cross-tenant data access in background jobs; potential data leakage.

**Recommendation:** 
1. Use async session with tenant-scoped repositories in Celery tasks
2. Validate `project.tenant_id == tenant_id` and `lead.tenant_id == tenant_id` before processing
3. Consider using the existing `BaseRepository` pattern

---

### MEDIUM: No Row-Level Security (RLS) at Database Level
**File:** `app/models/entities.py` - All models have `tenant_id` FK but no RLS policies

**Issue:** Application-level tenant isolation only. If SQL injection or direct DB access occurs, no database-enforced isolation exists.

**Recommendation:** Implement PostgreSQL Row Level Security policies on all tenant-scoped tables.

---

### MEDIUM: Webhook Endpoints Lack Tenant Validation
**File:** `app/api/real_estate.py` - `ingest_webhook` endpoint (lines 135-180)
```python
@router.post("/webhooks/ingest/{tenant_slug}")
async def ingest_webhook(tenant_slug: str, payload: dict, request: Request, db: AsyncSession = Depends(get_db)):
    tenant = await db.scalar(select(Tenant).where(Tenant.slug == tenant_slug))
    if not tenant:
        raise HTTPException(404, "Tenant not found")
    # ... processes lead without auth ...
```
**Issue:** Webhook endpoint uses `tenant_slug` from URL path but **no authentication**. Any caller knowing a tenant slug can ingest leads.

**Impact:** Lead injection, spam, data pollution.

**Recommendation:** 
- Require HMAC signature validation (Meta Lead Ads provides this)
- Or require API key per tenant
- Rate limit per tenant_slug

---

## 3. API Security Findings

### MEDIUM: CORS Allows All Methods and Headers
**File:** `app/main.py` (lines 41-48)
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=railway_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],      # Allows all HTTP methods
    allow_headers=["*"],      # Allows all headers
)
```
**Issue:** Overly permissive CORS. `allow_methods=["*"]` and `allow_headers=["*"]` with `allow_credentials=True` is a security anti-pattern.

**Recommendation:** Explicitly list required methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) and headers (`Authorization`, `Content-Type`, `X-Request-ID`).

---

### MEDIUM: No Rate Limiting on Any Endpoint
**Files:** All API routers
**Issue:** No rate limiting middleware configured. Endpoints vulnerable to:
- Brute force on `/v1/auth/login`
- Enumeration on `/v1/users`
- DoS on webhook ingestion
- Credential stuffing

**Recommendation:** Implement rate limiting (e.g., `slowapi` or custom middleware) with:
- Strict limits on auth endpoints (5 req/min per IP)
- Moderate limits on API endpoints (100 req/min per user)
- Higher limits on webhooks with signature validation

---

### LOW: Global Exception Handler Exposes Stack Traces in Logs Only
**File:** `app/main.py` (lines 81-87)
```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
```
**Issue:** While response is generic (good), no structured error logging with request_id for debugging.

**Recommendation:** Add structured logging with request_id correlation.

---

### LOW: Health Endpoint Has Overly Broad Exception Handler
**File:** `app/api/health.py` (line 16)
```python
except (HTTPException, Exception):  # BLE001 - catches all exceptions
```
**Issue:** Catches all exceptions including programming errors (TypeError, AttributeError) which should surface as 500.

**Recommendation:** Only catch expected exceptions (e.g., `asyncpg` connection errors).

---

## 4. Dependency Vulnerabilities (pip-audit Results)

### HIGH: python-jose 3.5.0 - PYSEC-2026-4298
**Vulnerability:** Algorithm confusion attack in JWT validation  
**Fix:** Upgrade to `python-jose>=3.5.1` (check latest)

---

### HIGH: pip 24.0 - Multiple Vulnerabilities
**Vulnerabilities:** PYSEC-2026-1795, PYSEC-2026-1796, PYSEC-2026-2875, PYSEC-2026-2876, PYSEC-2026-196, PYSEC-2026-3721  
**Fix:** Upgrade pip to ≥ 26.1.2 (not a runtime dependency but affects build)

---

### MEDIUM: setuptools 65.5.0 - Multiple Vulnerabilities
**Vulnerabilities:** PYSEC-2022-43012, PYSEC-2025-49, PYSEC-2026-1918, PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w  
**Fix:** Upgrade setuptools to ≥ 84.1.0 (build dependency)

---

### MEDIUM: ecdsa 0.19.2 - PYSEC-2026-1325
**Vulnerability:** Timing attack in ECDSA signature verification  
**Transitive dependency of:** python-jose[cryptography]  
**Fix:** Upgrade ecdsa to ≥ 0.19.3 (will come with python-jose upgrade)

---

### MEDIUM: Missing Security-Related Dependencies
**Missing:**
- `slowapi` or `fastapi-limiter` - Rate limiting
- `bcrypt` or `passlib[bcrypt]` - Currently using `pwdlib[argon2]` (OK)
- `cryptography` - Already via python-jose[cryptography]
- `httpx` - Already present but check version for security fixes

---

### LOW: Outdated Dependencies (Non-Security)
| Package | Current | Latest | Notes |
|---------|---------|--------|-------|
| fastapi | 0.115.x | 0.115.x | OK |
| pydantic | 2.9.x | 2.10.x | Minor updates |
| sqlalchemy | 2.0.35 | 2.0.36+ | Minor |
| redis | 5.1.x | 5.2.x | Minor |
| celery | 5.4.x | 5.4.x | OK |
| httpx | 0.27.x | 0.28.x | Check changelog |

---

## 5. Secrets Management Findings

### HIGH: Default SECRET_KEY in Test Config
**File:** `tests/conftest.py` (line 5)
```python
os.environ.setdefault("SECRET_KEY", "test-secret-key-with-more-than-32-characters")
```
**Issue:** Hardcoded test secret. If accidentally used in production, JWTs would be forgeable.

**Impact:** Test configuration could leak to production.

**Recommendation:** Use `pytest-env` or require explicit env var; fail fast if not set in non-test env.

---

### MEDIUM: Mock Mode Defaults to True
**File:** `app/core/config.py` (line 40)
```python
mock_mode: bool = True
```
**Issue:** `mock_mode=True` by default enables:
- Plaintext OTP in responses
- Plaintext invitation tokens
- Dry-run mode for WhatsApp/Voice integrations

**Impact:** If deployed without explicit `MOCK_MODE=false`, sensitive data exposed.

**Recommendation:** Default to `False`; require explicit opt-in for development.

---

### LOW: Database URL Defaults to SQLite
**File:** `app/core/config.py` (line 35)
```python
database_url: str = "sqlite+aiosqlite:///./remo.db"
```
**Issue:** SQLite default unsuitable for production (no connection pooling, no concurrent writes).

**Recommendation:** Require `DATABASE_URL` env var in production; validate asyncpg URL format.

---

### INFO: Redis URL Defaults to Localhost
**File:** `app/core/config.py` (line 37)
```python
redis_url: str = "redis://localhost:6379/0"
```
**Issue:** Localhost default works for dev but will fail in production.

**Recommendation:** Document required production env vars clearly.

---

## 6. Data Protection Findings

### MEDIUM: PII in Audit Logs Without Retention Policy
**File:** `app/models/entities.py` - `AuditLog` model (line ~350)
```python
class AuditLog(Base):
    details: Mapped[dict] = Field(default_factory=dict, sa_column=Column(JSON))
```
**Issue:** Audit logs store arbitrary `details` JSON which may contain PII (emails, phone numbers from webhook payloads). No retention/archival policy implemented.

**Recommendation:** 
- Implement PII scrubbing before audit logging
- Add retention policy (e.g., 90 days hot, 7 years cold)
- Encrypt sensitive fields at rest

---

### MEDIUM: Lead Phone/Email Stored Without Encryption
**File:** `app/models/entities.py` - `Lead` model
```python
phone: Mapped[str] = Field(sa_column=Column(String(20), nullable=False))
email: Mapped[str | None] = Field(default=None, sa_column=Column(String(255), nullable=True))
```
**Issue:** PII stored in plaintext. No field-level encryption.

**Recommendation:** Consider pgcrypto or application-level encryption for PII fields.

---

### LOW: No Secure Headers Middleware
**File:** `app/main.py`
**Issue:** Missing security headers:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy` (formerly Feature-Policy)
- `Strict-Transport-Security` (HSTS) for production

**Recommendation:** Add `fastapi.middleware.httpsredirect.HTTPSRedirectMiddleware` and security headers middleware.

---

## 7. Infrastructure/Configuration Findings

### MEDIUM: Alembic Migration Uses Dynamic Table Check (Race Condition)
**File:** `alembic/versions/0002_real_estate_models.py` (lines 29-30)
```python
if sa.inspect(op.get_bind()).has_table("projects"):
    return
```
**Issue:** Migration checks table existence at runtime. If multiple instances run migration concurrently, race condition possible.

**Recommendation:** Use proper Alembic version tracking; remove runtime table check.

---

### MEDIUM: Celery Configured for Eager Mode in Development
**File:** `app/workers/celery_app.py` (lines 6-18)
```python
_always_eager = settings.environment == "development" or not settings.redis_url or settings.redis_url == "redis://localhost:6379/0"
```
**Issue:** `task_always_eager=True` executes tasks synchronously in-process. This:
- Masks async/concurrency bugs
- Different error handling than production
- No retry behavior testing

**Recommendation:** Use real Redis even in development (Docker); only use eager mode for unit tests.

---

### LOW: Docker/Deployment Config Has Hardcoded Values
**Files:** `Dockerfile`, `railway.json`, `docker-compose.yml`
**Issue:** Some configuration values hardcoded rather than fully env-driven.

**Recommendation:** Full 12-factor config via environment variables.

---

### LOW: No Content Security Policy (CSP)
**File:** `app/main.py`
**Issue:** No CSP header for API responses (less critical for API-only but good practice).

---

### INFO: Deprecated `@app.on_event("startup")` Usage
**File:** `app/main.py` (line 51)
```python
@app.on_event("startup")
async def on_startup():
```
**Issue:** Deprecated in FastAPI; should use lifespan handlers.

**Recommendation:** Migrate to `lifespan` async context manager.

---

## 8. Test Coverage Gaps (Security-Focused)

### Missing Security Test Scenarios:

| Scenario | Current Coverage | Required |
|----------|------------------|----------|
| Cross-tenant data access (API) | ✅ test_cross_tenant_user_id_is_not_disclosed | Add for Projects/Leads/SiteVisits |
| Cross-tenant data access (Celery) | ❌ None | **Critical** - test task isolation |
| JWT token expiry handling | ❌ None | Test 401 on expired access token |
| Refresh token replay attack | ❌ None | Test second use of rotated token returns 401 |
| Refresh token concurrent rotation | ❌ None | Test race condition |
| Password reset token brute force | ❌ None | Test rate limiting |
| OTP/invitation token exposure | ❌ None | Test mock_mode=False in production config |
| Webhook signature validation | ❌ None | Test HMAC verification |
| Rate limiting enforcement | ❌ None | Test 429 responses |
| CORS preflight/origin validation | ❌ None | Test blocked origins |
| SQL injection attempts | ❌ None | Test parameterized queries |
| Large payload DoS | ❌ None | Test request size limits |
| Audit log PII scrubbing | ❌ None | Test no PII in details |

---

## 9. Git/Repository Findings

### No Sensitive Data in Git History (Verified)
- `git log --all --full-history --oneline -- "**/*secret*"` - No matches
- `git log --all --full-history --oneline -- "**/*key*"` - No matches  
- `git log --all --full-history --oneline -- "**/.env*"` - No matches
- No `.env` files committed (verified in `.gitignore`)

### Branch Protection
- Main branch: Unknown (check GitHub/GitLab settings)
- PR reviews: Unknown
- Signed commits: Not enforced

---

## 10. Recommended Fixes Priority Order

### Phase 2a: Critical/High (Do Immediately)
1. **Fix python-jose vulnerability** - Upgrade to ≥ 3.5.1
2. **Fix refresh token rotation race condition** - Atomic update with token_version
3. **Secure Celery tasks** - Use async tenant-scoped repositories
4. **Add rate limiting** - Auth endpoints first, then all APIs
5. **Fix CORS** - Explicit methods/headers
6. **Change mock_mode default to False** - Require explicit opt-in

### Phase 2b: Medium (Do Before Production)
7. **Add webhook HMAC validation** - Meta Lead Ads signature verification
8. **Implement PostgreSQL RLS** - Database-level tenant isolation
9. **Add security headers middleware** - HSTS, CSP, X-Frame-Options
10. **Fix Alembic migration race condition** - Remove runtime table check
11. **Add PII protection in audit logs** - Scrubbing + retention
12. **Add field-level encryption for PII** - Phone, email
13. **Fix test SECRET_KEY** - Fail fast if not set
14. **Add comprehensive security test coverage** - All scenarios in Section 8

### Phase 2c: Low/Nice-to-Have
15. **Upgrade setuptools/pip** - Build dependencies
16. **Migrate to lifespan handlers** - Replace deprecated on_event
17. **Add CSP header**
18. **Full 12-factor config audit**
19. **Document production env var requirements**

---

## 11. Appendix: Files Requiring Changes

| File | Severity | Issue |
|------|----------|-------|
| `app/core/config.py` | High | secret_key validation, mock_mode default |
| `app/core/security.py` | Medium | JWT key rotation support |
| `app/services/auth.py` | High | refresh rotation, password reset rate limit, OTP exposure |
| `app/api/auth.py` | Medium | Rate limiting needed |
| `app/api/deps.py` | Low | Request ID correlation |
| `app/api/real_estate.py` | High | Webhook HMAC validation |
| `app/api/health.py` | Low | Exception handler |
| `app/main.py` | Medium | CORS, security headers, lifespan |
| `app/workers/celery_app.py` | Medium | Remove eager mode default |
| `app/workers/tasks.py` | High | Tenant validation in Celery tasks |
| `app/models/entities.py` | Medium | PII encryption, RLS comments |
| `app/repositories/base.py` | Medium | Document tenant scoping contract |
| `alembic/versions/0002_real_estate_models.py` | Medium | Remove table existence check |
| `requirements.txt` / `pyproject.toml` | High | Upgrade python-jose, add rate limiter |
| `tests/conftest.py` | High | Remove hardcoded SECRET_KEY |
| `tests/test_foundation.py` | Medium | Add security test scenarios |
| `tests/test_real_estate.py` | Medium | Add security test scenarios |

---

## 12. Sign-Off

This audit was conducted in **READ-ONLY** mode per Phase 2 requirements. All findings documented above must be reviewed and approved before implementation begins in Phase 3.

**Next Step:** Await explicit approval to proceed with Phase 3 fixes.