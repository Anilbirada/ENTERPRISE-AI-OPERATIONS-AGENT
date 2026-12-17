# System Architecture

## 1. High-Level Overview

The **Enterprise AI Operations Agent** is engineered as a layered, multi-tenant web application separating presentation, API orchestration, AI reasoning, authorized tool execution, and persistent storage.

---

## 2. System Context Diagram

```mermaid
flowchart LR
    EMP["Employee"] -->|"Policy Q&A, Tickets, Access Requests"| SYS["Enterprise AI Operations Agent"]
    MGR["Manager / Approver"] -->|"Approve or Reject Access Requests"| SYS
    ADM["IT / HR / Super Admin"] -->|"Upload Policies, Manage Users, Audit"| SYS
    SYS -->|"Optional LLM & Embeddings"| LLM["OpenAI / Anthropic API"]
    SYS -->|"Optional Traces"| LF["Langfuse Observability"]
    SYS -->|"Persistence & Vector Search"| DB[("PostgreSQL 16 + pgvector")]
```

**Technical Explanation**: Three primary personas interact with the platform over HTTPS. External AI model providers (`OpenAI` or `Anthropic`) and `Langfuse` are optional configurable integrations; when `LLM_PROVIDER=local_fallback`, the system operates self-contained without external LLM calls.

---

## 3. High-Level Architecture Diagram

```mermaid
flowchart TD
    FE["React 19 + TypeScript SPA (frontend/)"] -->|"REST JSON + Bearer JWT"| API["FastAPI Backend (backend/app/main.py)"]
    API --> MW["CORS + SlidingWindowRateLimiter + Auth/RBAC"]
    MW --> ORC["LangGraph Orchestrator (orchestrator.py)"]
    ORC --> RAG["RAG Pipeline (rag/ingestion.py, retriever.py)"]
    ORC --> MCP["MCPToolExecutor (services/mcp_service.py)"]
    MCP -->|"Standalone Option"| MCPSRV["FastMCP Server (mcp_server/server.py)"]
    RAG --> DB[("PostgreSQL 16 + pgvector / SQLite Dev")]
    MCP --> DB
    API --> APP["Approval Engine (services/approval_service.py)"]
    APP --> DB
```

**Technical Explanation**: The React SPA communicates with FastAPI (`/api/v1/*`). FastAPI enforces rate limiting, JWT validation, and RBAC before invoking either standard CRUD services or the LangGraph orchestrator.

---

## 4. Component Architecture Diagram

```mermaid
flowchart TB
    subgraph Frontend ["Frontend (React + Vite)"]
        UI["App.tsx (10 Enterprise Views)"]
        LOGIN["LoginView.tsx"]
        CLIENT["api/client.ts"]
        UI --> CLIENT
        LOGIN --> CLIENT
    end

    subgraph Backend ["Backend (FastAPI)"]
        ROUTES["api/v1/ (auth, agent, knowledge, tickets, approvals, operations)"]
        SEC["core/security.py & logging_config.py"]
        LG["agents/orchestrator.py & guardrails.py"]
        RAGS["rag/ (embeddings, ingestion, retriever)"]
        MCPE["services/mcp_service.py"]
        APPR["services/approval_service.py"]
        AUD["services/audit_service.py"]
        ROUTES --> SEC
        ROUTES --> LG
        ROUTES --> RAGS
        ROUTES --> APPR
        LG --> MCPE
        MCPE --> RAGS
        MCPE --> AUD
        APPR --> AUD
    end

    CLIENT --> ROUTES
```

**Technical Explanation**: Business logic is cleanly separated into domain services (`rag/`, `agents/`, `services/`). Both `api/v1/knowledge.py` and `MCPToolExecutor` reuse the same `rag/retriever.py` search engine, and all privileged state changes write to `audit_service.py`.

---

## 5. Data Flow Diagram

```mermaid
flowchart LR
    Q["User Natural-Language Query"] --> G["Security Guardrail Check"]
    G -->|"Bypass / Escalation Detected"| BLK["Status: blocked + AuditLog (denied)"]
    G -->|"Safe"| CLS["Intent & Department Classifier"]
    CLS -->|"policy_question"| SP["MCP: search_policy -> RAG Retriever"]
    CLS -->|"support_ticket"| CT["MCP: create_support_ticket -> SupportTicket"]
    CLS -->|"access_request"| AR["MCP: submit_access_request -> ApprovalRequest (pending)"]
    SP --> RESP["Response Synthesis + Citations + AIRequest + AuditLog"]
    CT --> RESP
    AR --> RESP
```

**Technical Explanation**: Every query is first evaluated by `check_security_guardrails`. Allowed queries are classified and routed to either `rag_agent` or `tool_agent`, returning structured `AgentQueryResponse` payloads with `trace_id`, `latency_ms`, and citations.

---

## 6. Deployment Architecture Diagram

```mermaid
flowchart TD
    USER["Users (HTTPS)"] --> CF["CloudFront + S3 (React SPA)"]
    USER --> ALB["Application Load Balancer (ACM TLS 1.3)"]
    subgraph VPC ["AWS VPC (Private Subnets)"]
        ALB --> ECS_API["ECS Fargate: FastAPI Backend (:8000)"]
        ECS_API --> ECS_MCP["ECS Fargate: MCP Server"]
        ECS_API --> RDS[("Amazon RDS PostgreSQL 16 + pgvector (:5432)")]
        ECS_MCP --> RDS
        ECS_API --> SM["AWS Secrets Manager"]
        ECS_API --> CW["CloudWatch Logs"]
    end
```

**Technical Explanation**: In production (defined in `infra/aws/ecs-task-definition.json` and `docker-compose.yml`), the database and MCP server run in isolated private networks with no public exposure. Note: Live AWS provisioning is **NOT IMPLEMENTED** yet and awaits explicit user approval.

---

## 7. Security Architecture Diagram

```mermaid
flowchart TD
    REQ["Incoming HTTP Request"] --> RL["SlidingWindowRateLimiter (60 req/min/IP)"]
    RL --> JWT["PyJWT HS256 Verification + Active Employee Check"]
    JWT --> RBAC["require_roles() Role Enforcement"]
    RBAC --> GUARD["Prompt-Injection & Bypass Guardrails"]
    GUARD --> MCPV["MCP Pydantic Schema + Timeout + Idempotency"]
    MCPV --> HITL["Approval Gate (Payload SHA-256 + Non-Self-Approval + Expiry)"]
    HITL --> RED["SensitiveDataFilter + Redacted AuditLog"]
```

**Technical Explanation**: Security is enforced at every boundary—network rate limiting, JWT authentication, FastAPI role dependencies, AI guardrails, MCP schema validation, and backend-verified approval integrity.

---

## 8. Scalability, Fault Tolerance & Recovery

- **Stateless Backend & Frontend**: FastAPI and Nginx containers hold no in-memory session state (JWTs are stateless), enabling horizontal scaling behind an ALB.
- **Rate Limiter Caveat**: `SlidingWindowRateLimiter` in `backend/app/core/security.py` uses an in-memory `defaultdict(deque)` per process; multi-replica production deployments should back this with Redis or AWS WAF.
- **Fault Tolerance**:
  - OpenAI/Anthropic embedding or chat failures fall back safely to `local_fallback` or return structured error responses (`status="failed"`).
  - Langfuse failures are caught silently in `observability.py` so observability outages never block employee requests.
  - `MCPToolExecutor.execute_async` enforces `asyncio.wait_for` timeouts (`MCP_TOOL_TIMEOUT_SECONDS=10`).
