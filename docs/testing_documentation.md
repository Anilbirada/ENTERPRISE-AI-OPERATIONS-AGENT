# Testing and Quality Documentation

## 1. Automated Test Suite

- **Framework**: `pytest 8.3.4`, `pytest-asyncio 0.25.0`, FastAPI `TestClient` (`httpx 0.28.1`).
- **Test File**: `backend/tests/test_enterprise_ops.py`
- **Command**:
  ```powershell
  backend\.venv\Scripts\python.exe -m pytest backend\tests\test_enterprise_ops.py -v
  ```
- **Latest Verified Result**: **9 passed, 0 failed** (17.08s, 1 deprecation warning from `starlette.testclient` `anyio.abc.BlockingPortal`).

### Verified Test Cases
| Test Function | Coverage Area | Result |
|---|---|---|
| `test_health_endpoints` | `/health` and `/health/ready` DB connectivity | PASSED |
| `test_rbac_and_auth_enforcement` | Invalid login `401`, employee blocked `403` on audit logs & doc upload | PASSED |
| `test_scenario_1_policy_question_and_citation` | RAG policy search, citation return, answer accuracy | PASSED |
| `test_unsupported_policy_question_refuses_hallucination` | Empty retrieval refuses unsupported policy answer | PASSED |
| `test_scenario_2_support_ticket_creation` | LangGraph → MCP `create_support_ticket` → DB persistence | PASSED |
| `test_scenario_3_sensitive_access_request_and_human_approval` | Pending approval, self-approval `403`, manager approval, `409` duplicate block | PASSED |
| `test_scenario_4_invalid_unauthorized_request` | Guardrail blocks bypass attempt + logs `AuditLog(outcome="denied")` | PASSED |
| `test_scenario_5_failures_validation_and_redaction` | Invalid `.exe` upload `400`, `redact_sensitive_text()` masking | PASSED |
| `test_mcp_tools_independently_and_idempotency` | Unknown tool `MCPToolError`, ticket idempotency, status & employee lookup | PASSED |

## 2. Frontend Build Verification
- **Command**: `cd frontend; npm.cmd run build` (`tsc -b && vite build`)
- **Latest Verified Result**: **PASSED** (0 TypeScript errors; production bundle built in `dist/`).

## 3. Known Limitations & Gaps
- Backend tests run against an isolated SQLite test DB with `LLM_PROVIDER=local_fallback` (live PostgreSQL `pgvector` `<=>` distance queries and live OpenAI/Anthropic API calls are **NOT** exercised in the offline unit suite).
- Dedicated frontend unit tests (Vitest), browser E2E tests (Playwright), and load tests (Locust/k6) are **NOT IMPLEMENTED**.
