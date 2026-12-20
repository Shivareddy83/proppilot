# Engineering Rules

1. Preserve working product behavior unless a change is required.
2. Keep routes thin; put use-case orchestration in application modules.
3. Keep external providers behind infrastructure adapters.
4. Never trust a tenant ID from the browser.
5. Never expose secrets or OTP values in production.
6. Do not swallow provider failures.
7. Make retries and idempotency explicit for asynchronous operations.
8. Add regression tests for every production bug that matters.
9. Do not claim an integration is verified until it has actually run.
10. Use `PASS`, `FAIL`, `BLOCKED`, and `NOT VERIFIED` in verification reports.

## Verification

```text
frontend: install → lint → test → build
backend: install → pytest → startup → /health → /ready → /openapi.json
integration: PostgreSQL → Redis → SMTP/n8n/provider adapters
E2E: signup → verification → login → onboarding → lead → automation
```
