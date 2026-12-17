# Security Configuration

1. **Authentication & RBAC**: JWT (`HS256`) + `bcrypt` password hashing; roles `employee`, `manager`, `it_admin`, `hr_admin`, `super_admin`.
2. **Human Approval Enforcement**: Sensitive actions (`submit_access_request`) create a `pending` `ApprovalRequest` with SHA-256 `payload_hash`, `expires_at`, and `idempotency_key`. Self-approval is blocked (`403`) and duplicate execution is blocked (`409`).
3. **AI Safety Guardrails**: `guardrails.py` blocks privilege-escalation and bypass attempts (`"without approval"`, prompt injection) and logs `outcome="denied"` in `audit_logs`.
4. **Log Redaction**: `SensitiveDataFilter` and `audit_service.py` mask bearer tokens, API keys, passwords, and SSNs.
5. **Rate Limiting & CORS**: Sliding-window per-IP rate limiting + strict `CORS_ORIGINS` allowlist.
6. **Zero Hardcoded Secrets**: All production secrets are injected via AWS Secrets Manager / GitHub OIDC.
