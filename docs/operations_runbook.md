# Operations Runbook

## 1. Health & Readiness Monitoring
- **Liveness**: `GET /health` → expects HTTP `200` (`{"status": "ok"}`).
- **Readiness**: `GET /health/ready` → executes `SELECT 1`; HTTP `503` indicates database connectivity failure.

## 2. Log Inspection & Redaction
- Application logs emit via `enterprise_ai_ops` logger with `SensitiveDataFilter` redacting bearer tokens, API keys, passwords, and SSNs.
- Security events (`auth.login`, `agent.security_guardrail`, `approval.*`, `mcp_tool.*`) are persisted in `audit_logs` and viewable in the **Audit Logs** UI tab (Manager/Admin).

## 3. AI Observability
- View request counts, average latency, blocked requests, and Langfuse status in the **AI Monitoring** UI tab (`GET /api/v1/operations/monitoring`).
- When `LANGFUSE_ENABLED=true`, traces are streamed to `LANGFUSE_HOST` using `trace_id` matching `ai_requests.trace_id`.

## 4. Incident Response & Recovery
1. **Database Unavailable**: Check RDS/PostgreSQL status and security group rules; `/health/ready` will alert `503`.
2. **LLM Provider Outage**: Temporarily switch `LLM_PROVIDER=local_fallback` in environment configuration to keep RAG retrieval, ticketing, and approvals operational.
3. **Database Backup & Restore**:
   - Backup: `pg_dump -Fc "$DATABASE_URL" > backup_$(date +%F).dump`
   - Restore: `pg_restore --clean --if-exists -d "$DATABASE_URL" backup_YYYY-MM-DD.dump`
