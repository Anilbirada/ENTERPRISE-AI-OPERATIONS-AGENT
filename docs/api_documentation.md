# API Documentation

Base URL: `/api/v1` (except health probes at `/health` and `/health/ready`).  
Interactive OpenAPI/Swagger UI: `/docs`.

```mermaid
flowchart LR
    CLIENT["Client (Bearer JWT)"] --> HEALTH["/health, /health/ready (Public)"]
    CLIENT --> AUTH["/api/v1/auth/*"]
    CLIENT --> AGENT["/api/v1/agent/*"]
    CLIENT --> KB["/api/v1/knowledge/*"]
    CLIENT --> TKT["/api/v1/tickets/*"]
    CLIENT --> APP["/api/v1/approvals/*"]
    CLIENT --> OPS["/api/v1/operations/*"]
```

All `/api/v1/*` routes enforce `SlidingWindowRateLimiter` (`429 Too Many Requests` when exceeded). Protected routes require `Authorization: Bearer <jwt>`.

---

## 1. Health Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | None | Liveness probe (`200 OK`: `{"status":"ok",...}`) |
| `GET` | `/health/ready` | None | Readiness probe executing `SELECT 1` (`200 OK` or `503 Service Unavailable`) |

---

## 2. Authentication & Employees (`/api/v1/auth`)

### `POST /api/v1/auth/login`
- **Auth**: Public
- **Request Body**: `{"email": "user@company.internal", "password": "<password>"}` (`password` min 4, max 128)
- **Responses**: `200 OK` (`TokenResponse`: `access_token`, `token_type`, `employee`), `401 Unauthorized`, `403 Forbidden` (inactive user).

### `GET /api/v1/auth/me`
- **Auth**: Any active authenticated employee
- **Response**: `200 OK` (`EmployeeOut`)

### `GET /api/v1/auth/employees`
- **Auth**: Any active authenticated employee (scoped to `current_employee.org_id`)
- **Response**: `200 OK` (`List[EmployeeOut]`)

### `POST /api/v1/auth/employees`
- **Auth**: `ADMIN_ROLES` (`it_admin`, `hr_admin`, `super_admin`)
- **Request Body**: `EmployeeCreate` (`employee_code`, `email`, `full_name`, `department`, `title`, `role`, `password` min 8 chars)
- **Responses**: `201 Created` (`EmployeeOut`), `403 Forbidden`, `409 Conflict` (duplicate email).

---

## 3. AI Operations Agent (`/api/v1/agent`)

### `POST /api/v1/agent/query`
- **Auth**: Any active authenticated employee
- **Request Body**: `{"query": "What is the annual leave policy?", "department_hint": null}` (`query` 2–4000 chars)
- **Response (`200 OK`)**:
  ```json
  {
    "request_id": "uuid",
    "trace_id": "uuid",
    "intent": "policy_question",
    "department": "HR",
    "status": "completed",
    "response_text": "Based on Annual & Sick Leave Policy...",
    "citations": [{"document_id": "uuid", "document_title": "Annual & Sick Leave Policy", "category": "HR Policies", "source_filename": "hr_leave_policy.txt", "score": 0.42, "excerpt": "..."}],
    "tool_used": "search_policy",
    "ticket_number": null,
    "approval_id": null,
    "latency_ms": 18
  }
  ```

### `GET /api/v1/agent/history`
- **Auth**: Any active authenticated employee (returns up to 100 recent requests for `current_employee.id`)
- **Response**: `200 OK` (`List[AIRequestOut]`)

---

## 4. Knowledge Base (`/api/v1/knowledge`)

### `GET /api/v1/knowledge/documents`
- **Auth**: Authenticated; optional query param `category`
- **Response**: `200 OK` (`List[DocumentOut]`)

### `POST /api/v1/knowledge/documents`
- **Auth**: `ADMIN_ROLES`
- **Content-Type**: `multipart/form-data` (`title`, `category`, `department`, `file` in `.pdf`/`.docx`/`.txt`/`.md`)
- **Responses**: `201 Created` (`DocumentOut`), `400 Bad Request` (invalid category/file), `403 Forbidden`.

### `GET /api/v1/knowledge/search`
- **Auth**: Authenticated; query params `q` (required), `category` (optional)
- **Response**: `200 OK` (`{"matches": [...]}`)

### `DELETE /api/v1/knowledge/documents/{document_id}`
- **Auth**: `ADMIN_ROLES` (soft-deactivates `is_active = False`)
- **Responses**: `204 No Content`, `404 Not Found`.

---

## 5. Support Tickets (`/api/v1/tickets`)

### `GET /api/v1/tickets`
- **Auth**: Authenticated (employees see own tickets; `APPROVER_ROLES | ADMIN_ROLES` see all org tickets)
- **Response**: `200 OK` (`List[TicketOut]`)

### `POST /api/v1/tickets`
- **Auth**: Authenticated
- **Request Body**: `TicketCreate` (`subject`, `description`, `category`, `priority` in `low|medium|high|critical`, `assigned_department`)
- **Response**: `201 Created` (`TicketOut`)

### `PATCH /api/v1/tickets/{ticket_id}/status`
- **Auth**: `APPROVER_ROLES | ADMIN_ROLES`
- **Request Body**: `{"status": "open|in_progress|resolved|closed"}`
- **Responses**: `200 OK` (`TicketOut`), `403 Forbidden`, `404 Not Found`.

---

## 6. Human Approvals (`/api/v1/approvals`)

### `GET /api/v1/approvals`
- **Auth**: Authenticated (employees see own requests; `APPROVER_ROLES` see all org approvals)
- **Response**: `200 OK` (`List[ApprovalOut]`)

### `POST /api/v1/approvals/{approval_id}/approve` & `.../reject`
- **Auth**: `APPROVER_ROLES` (`manager`, `it_admin`, `hr_admin`, `super_admin`)
- **Request Body**: `{"note": "Approved for Q4 reporting"}`
- **Responses**: `200 OK` (`ApprovalOut`), `400 Bad Request` (expired or payload hash mismatch), `403 Forbidden` (non-approver or self-approval), `404 Not Found`, `409 Conflict` (already processed).

---

## 7. Operations & Monitoring (`/api/v1/operations`)

| Method | Path | Auth | Response |
|---|---|---|---|
| `GET` | `/api/v1/operations/tools` | Authenticated | `{"tools": [...]}` (6 MCP tool definitions & JSON schemas) |
| `GET` | `/api/v1/operations/tool-executions` | `APPROVER_ROLES \| ADMIN_ROLES` | `List[ToolExecutionOut]` (last 100) |
| `GET` | `/api/v1/operations/audit-logs` | `APPROVER_ROLES \| ADMIN_ROLES` | `List[AuditLogOut]` (last 200) |
| `GET` | `/api/v1/operations/monitoring` | `APPROVER_ROLES \| ADMIN_ROLES` | `MonitoringSummary` |
