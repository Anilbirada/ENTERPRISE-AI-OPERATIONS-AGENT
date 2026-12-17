# Module and Component Documentation

## 1. Backend Core & Security (`backend/app/core/`)
- **Location**: `config.py`, `logging_config.py`, `security.py`
- **Responsibilities**: Environment configuration (`Settings`), sensitive-data log redaction (`SensitiveDataFilter`), `bcrypt` password hashing, `PyJWT` token issuance/verification, RBAC (`require_roles`), and `SlidingWindowRateLimiter`.
- **Dependencies**: `pydantic-settings`, `pyjwt`, `bcrypt`, `fastapi`.

## 2. Database Layer (`backend/app/db/` & `backend/app/models/`)
- **Location**: `session.py`, `entities.py`
- **Responsibilities**: SQLAlchemy 2.0 engine/session lifecycle, `init_db()` extension & table initialization, and 9 ORM models with `EmbeddingVector` dual-dialect support.

## 3. RAG Knowledge Engine (`backend/app/rag/`)
- **Location**: `embeddings.py`, `ingestion.py`, `retriever.py`
- **Responsibilities**:
  - `extract_text_from_bytes`: Extracts text from `.pdf` (`pypdf`), `.docx` (`python-docx`), `.txt`, and `.md`, rejecting empty/unsupported files.
  - `sanitize_document_text`: Redacts untrusted prompt-injection directives inside uploaded documents.
  - `chunk_text`: Word-boundary overlapping chunker (`RAG_CHUNK_SIZE=600`, `RAG_CHUNK_OVERLAP=100`).
  - `EmbeddingService`: Uses OpenAI embeddings when `LLM_PROVIDER=openai` and `OPENAI_API_KEY` is set, or deterministic 384-dim local hash embeddings (`_local_embed`).
  - `search_knowledge_base`: Metadata-filtered semantic search returning ranked excerpts above `RAG_MIN_SIMILARITY` (`0.18`).

## 4. LangGraph AI Agent (`backend/app/agents/`)
- **Location**: `orchestrator.py`, `guardrails.py`, `observability.py`
- **Agent Specification (`EnterpriseAgentOrchestrator`)**:
  - **Input**: `query` (str), `department_hint` (optional str), `employee` (`Employee` ORM context).
  - **State (`AgentState`)**: `query`, `intent`, `department`, `guardrail_passed`, `citations`, `tool_used`, `tool_output`, `ticket_number`, `approval_id`, `status`, `response_text`, `token_usage`, `error_message`.
  - **Graph Nodes**:
    1. `security_guardrail`: Calls `check_security_guardrails()`. Blocks bypass/escalation patterns and logs `AuditLog(outcome="denied")`.
    2. `classify_intent`: Classifies into `policy_question`, `support_ticket`, `access_request`, `ticket_status`, or `employee_lookup`, plus department (`HR`, `IT`, `Finance`, `Admin`, `Security`, `General`).
    3. `rag_agent`: Invokes MCP `search_policy` (with automatic fallback without department filter if department-scoped search returns empty).
    4. `tool_agent`: Dispatches `create_support_ticket`, `submit_access_request` (+ policy lookup), `get_ticket_status`, or `search_employee`.
    5. `generate_response`: Synthesizes grounded response (via OpenAI/Anthropic if configured, or deterministic grounded synthesis) and refuses unsupported policy queries.
  - **Observability**: Emits traces via `record_langfuse_trace()` when `LANGFUSE_ENABLED=true`.

## 5. MCP Server & Tool Executor (`mcp_server/` & `backend/app/services/mcp_service.py`)
- **Location**: `mcp_server/server.py` (FastMCP), `mcp_server/schemas.py`, `backend/app/services/mcp_service.py` (`MCPToolExecutor`).
- **Registered Tools (6)**:
  1. `search_policy`: Semantic policy search (`SearchPolicyInput` → `SearchPolicyOutput`).
  2. `create_support_ticket`: Creates `SupportTicket` with idempotency (`CreateSupportTicketInput` → `CreateSupportTicketOutput`).
  3. `search_employee`: Organization-scoped directory lookup (`SearchEmployeeInput` → `SearchEmployeeOutput`).
  4. `get_ticket_status`: Ticket status lookup with requester/staff authorization (`GetTicketStatusInput` → `GetTicketStatusOutput`).
  5. `submit_access_request`: Creates `ApprovalRequest` (`requires_approval=True`) with SHA-256 `payload_hash` and expiration (`SubmitAccessRequestInput` → `SubmitAccessRequestOutput`).
  6. `get_request_details`: AI request status lookup (`GetRequestDetailsInput` → `GetRequestDetailsOutput`).

## 6. Approval, Audit & Seeding Services (`backend/app/services/`)
- `approval_service.py`: Enforces `APPROVER_ROLES`, non-self-approval, `pending` state lock, expiration check, payload hash verification, and atomic provisioning.
- `audit_service.py`: Redacts sensitive keys/patterns before writing `AuditLog`.
- `seed_service.py`: Seeds dev accounts & 3 starter policies strictly when `APP_ENV == "development"` and `organizations` is empty.

## 7. Frontend Application (`frontend/src/`)
- `App.tsx`, `LoginView.tsx`, `api/client.ts`, `types/index.ts`: Implements all 10 role-gated views (Employee Dashboard, AI Assistant, Request History, Ticket Management, Knowledge Base, Manager Approvals, Admin Dashboard, Tool Management, Audit Logs, AI Monitoring).
