# Application Workflow Documentation

## 1. End-to-End Application Workflow

```mermaid
flowchart TD
    START["Employee Opens Portal"] --> LOGIN["POST /api/v1/auth/login (JWT Issued)"]
    LOGIN --> QUERY["Employee Submits Request to AI Assistant"]
    QUERY --> GUARD{"Security Guardrails Pass?"}
    GUARD -->|"No"| BLOCK["Status: blocked + AuditLog (denied)"]
    GUARD -->|"Yes"| INTENT["Classify Intent & Department"]
    INTENT -->|"policy_question"| RAG["RAG Search (search_policy)"]
    INTENT -->|"support_ticket"| TKT["Create Ticket (create_support_ticket)"]
    INTENT -->|"access_request"| ACC["Submit Access Request (submit_access_request)"]
    ACC --> PENDING["Status: pending_approval"]
    PENDING --> MGR{"Manager Approves?"}
    MGR -->|"Approve"| EXEC["Status: executed + Provisioning Ticket"]
    MGR -->|"Reject"| REJ["Status: rejected"]
```

**Explanation**: Every user interaction passes through authentication, guardrail inspection, intent routing, and (for sensitive access) human manager approval before any privileged action executes.

---

## 2. User Request Sequence Diagram

```mermaid
sequenceDiagram
    actor Employee
    participant UI as "React SPA"
    participant API as "FastAPI /api/v1/agent/query"
    participant LG as "LangGraph Orchestrator"
    participant MCP as "MCPToolExecutor"
    participant DB as "PostgreSQL / pgvector"

    Employee->>UI: Enter natural-language request
    UI->>API: POST /api/v1/agent/query (Bearer JWT)
    API->>LG: orchestrator.run(query)
    LG->>LG: security_guardrail_node
    LG->>LG: classify_intent_node
    alt Policy Question
        LG->>MCP: execute_sync("search_policy")
        MCP->>DB: Vector / cosine similarity search
        DB-->>MCP: Top-K DocumentChunks
        MCP-->>LG: Citations
    else Support Ticket / Access Request
        LG->>MCP: execute_sync(tool_name, payload)
        MCP->>DB: Insert SupportTicket or ApprovalRequest
        DB-->>MCP: Persisted record
    end
    LG->>DB: Save AIRequest & AuditLog
    LG-->>API: AIRequest result
    API-->>UI: AgentQueryResponse (JSON)
```

**Explanation**: The UI never talks directly to the database or LLM provider; all orchestration, tool execution, and persistence happen server-side.

---

## 3. API Communication Sequence Diagram (Human Approval Flow)

```mermaid
sequenceDiagram
    actor Manager
    participant UI as "Manager Approvals View"
    participant API as "POST /api/v1/approvals/{id}/approve"
    participant SVC as "approval_service.py"
    participant DB as "PostgreSQL"

    Manager->>UI: Click Approve
    UI->>API: POST /approve {note} (Bearer JWT)
    API->>SVC: process_approval_decision()
    SVC->>SVC: Verify role in APPROVER_ROLES
    SVC->>DB: Load ApprovalRequest (scoped by org_id)
    SVC->>SVC: Verify requester != reviewer, status == pending, not expired, SHA-256 hash valid
    SVC->>DB: Insert SupportTicket (PRV-...) & update status = executed
    SVC->>DB: Insert AuditLog (approval.approved_and_executed)
    SVC-->>API: Updated ApprovalRequest
    API-->>UI: 200 OK
```

**Explanation**: Approval verification is strictly backend-enforced; duplicate approvals return `409 Conflict` and expired requests transition to `expired` with `400 Bad Request`.

---

## 4. Database Interaction Flow

```mermaid
flowchart LR
    REQ["FastAPI Endpoint"] --> DEP["Depends(get_db) -> SessionLocal()"]
    DEP --> ORM["SQLAlchemy 2.0 ORM Query / Insert"]
    ORM -->|"PostgreSQL"| PG["pgvector Vector <=> Cosine Distance"]
    ORM -->|"SQLite Dev/Test"| SQ["JSON Embedding + NumPy Cosine"]
    ORM --> COMMIT["db.commit() + db.refresh()"]
    COMMIT --> CLOSE["finally: db.close()"]
```

**Explanation**: Each HTTP request receives an isolated SQLAlchemy session via `get_db()`, ensuring deterministic connection cleanup.

---

## 5. Application State Transition Diagram (Approval Lifecycle)

```mermaid
stateDiagram-v2
    [*] --> pending: "submit_access_request"
    pending --> executed: "Manager Approves (atomic provisioning)"
    pending --> rejected: "Manager Rejects"
    pending --> expired: "expires_at < now()"
    executed --> [*]
    rejected --> [*]
    expired --> [*]
```

**Explanation**: Once an `ApprovalRequest` leaves `pending`, it enters a terminal state (`executed`, `rejected`, or `expired`), preventing duplicate execution.

---

## 6. Background Processing & Notifications

- **Background Workers**: Standalone background job queues (Celery/RQ) are **NOT IMPLEMENTED**; document chunking/embedding and agent orchestration run synchronously within the FastAPI request lifecycle (with `asyncio.wait_for` available on `MCPToolExecutor.execute_async`).
- **Notifications**: Email/Slack push notifications are **NOT IMPLEMENTED**; pending approvals are surfaced in real time on the Manager Approval Dashboard (`GET /api/v1/approvals`).
