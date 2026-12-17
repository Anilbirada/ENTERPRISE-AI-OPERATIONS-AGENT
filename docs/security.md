# Security Documentation

## 1. Implemented Security Controls

| Control | Implementation | Source |
|---|---|---|
| **Authentication** | JWT (`HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=60`) via `PyJWT` | `backend/app/core/security.py` |
| **Password Security** | `bcrypt` salted hashing (`hash_password`, `verify_password`) | `backend/app/core/security.py` |
| **RBAC** | 5 roles (`employee`, `manager`, `it_admin`, `hr_admin`, `super_admin`) enforced via `require_roles()` | `backend/app/core/security.py` |
| **Tenant Isolation** | All queries filter by `org_id == current_employee.org_id` | `backend/app/api/v1/*`, `mcp_service.py` |
| **Input Validation** | Strict Pydantic v2 schemas on all API & MCP tool inputs | `api_schemas.py`, `mcp_server/schemas.py` |
| **SQL Injection Protection** | Parameterized SQLAlchemy 2.0 ORM queries (no raw string interpolation) | `backend/app/` |
| **Prompt-Injection & Bypass Guardrails** | `check_security_guardrails()` blocks bypass/escalation; `sanitize_document_text()` strips untrusted directives | `guardrails.py`, `ingestion.py` |
| **Human Approval Integrity** | SHA-256 `payload_hash`, `expires_at`, self-approval block (`403`), duplicate lock (`409`) | `approval_service.py` |
| **Rate Limiting** | `SlidingWindowRateLimiter` (`RATE_LIMIT_REQUESTS_PER_MINUTE=60`) | `backend/app/core/security.py` |
| **Log & Audit Redaction** | `SensitiveDataFilter` & `_redact_dict()` mask bearer tokens, API keys, passwords, SSNs | `logging_config.py`, `audit_service.py` |
| **Audit Logging** | Immutable `audit_logs` records for logins, agent runs, guardrails, approvals, tools | `audit_service.py` |
| **Production Seed Guard** | `seed_development_data()` only executes when `APP_ENV == "development"` | `seed_service.py` |

## 2. Recommended Production Hardening (Not Yet Implemented)
1. **Distributed Rate Limiting**: Replace in-memory `SlidingWindowRateLimiter` with Redis or AWS WAF for multi-replica ECS deployments.
2. **Startup Secret Validation**: Enforce fail-fast startup check when `APP_ENV == "production"` if `SECRET_KEY` still equals the default dev string.
3. **Refresh Tokens & Token Revocation**: Add short-lived access tokens + revocable refresh tokens or SSO/OIDC integration.
4. **CSP & Security Headers**: Add `Content-Security-Policy`, `X-Frame-Options`, and `Strict-Transport-Security` headers in `frontend/nginx.conf` / CloudFront.
5. **Automated Dependency Scanning**: Add `pip-audit` and `npm audit` steps to `.github/workflows/ci.yml`.
