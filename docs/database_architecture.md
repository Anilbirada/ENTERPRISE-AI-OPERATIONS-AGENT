# Database Architecture

## 1. Database Technology & Dual-Dialect Design

- **Production Database**: **PostgreSQL 16** with the **`pgvector`** extension (`pgvector/pgvector:pg16`).
- **Development / Isolated Test Support**: **SQLite** (`sqlite:///./enterprise_ai_ops.db`) via SQLAlchemy 2.0.
- **Vector Column Abstraction**: `EmbeddingVector` (`TypeDecorator` in `backend/app/models/entities.py`) maps to `pgvector.sqlalchemy.Vector(dim)` on PostgreSQL and `JSON` on SQLite, allowing full local/CI testing without a running PostgreSQL server.
- **Connection Pooling**: Configured in `backend/app/db/session.py` with `pool_pre_ping=True`.

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ EMPLOYEES : "employs"
    ORGANIZATIONS ||--o{ DOCUMENTS : "owns"
    ORGANIZATIONS ||--o{ AI_REQUESTS : "scopes"
    ORGANIZATIONS ||--o{ SUPPORT_TICKETS : "scopes"
    ORGANIZATIONS ||--o{ APPROVAL_REQUESTS : "scopes"
    ORGANIZATIONS ||--o{ TOOL_EXECUTIONS : "scopes"
    ORGANIZATIONS ||--o{ AUDIT_LOGS : "scopes"

    EMPLOYEES ||--o{ DOCUMENTS : "uploads"
    EMPLOYEES ||--o{ AI_REQUESTS : "submits"
    EMPLOYEES ||--o{ SUPPORT_TICKETS : "requests"
    EMPLOYEES ||--o{ APPROVAL_REQUESTS : "requests / reviews"
    EMPLOYEES ||--o{ TOOL_EXECUTIONS : "triggers"

    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : "splits into"
```

---

## 3. Table Specifications

### `organizations`
- **PK**: `id` (`String(36)` UUID)
- **Columns**: `name` (`String(200)`), `slug` (`String(100)`, unique, indexed), `created_at` (`DateTime(timezone=True)`).

### `employees`
- **PK**: `id` (`String(36)` UUID)
- **FK**: `org_id` → `organizations.id` (`CASCADE`)
- **Constraints**: Unique `email`, Unique `(org_id, employee_code)` (`uq_org_employee_code`).
- **Columns**: `employee_code`, `email`, `full_name`, `department`, `title`, `role` (`employee` | `manager` | `it_admin` | `hr_admin` | `super_admin`), `manager_id`, `hashed_password`, `is_active`, `created_at`.

### `documents` & `document_chunks`
- **`documents`**: `id` (PK), `org_id` (FK), `title`, `category` (indexed), `department` (indexed), `source_filename`, `file_type` (`pdf` | `docx` | `txt` | `md`), `uploaded_by` (FK → `employees.id`), `chunk_count`, `is_active`, `created_at`.
- **`document_chunks`**: `id` (PK), `document_id` (FK → `documents.id` `CASCADE`), `org_id` (FK), `chunk_index`, `content` (`Text`), `metadata_json` (`JSON`), `embedding` (`EmbeddingVector(384)`), `created_at`.

### `ai_requests`
- **PK**: `id` (`String(36)` UUID)
- **FKs**: `org_id` → `organizations.id`, `employee_id` → `employees.id`
- **Columns**: `query`, `intent`, `department`, `status` (`completed` | `pending_approval` | `blocked` | `failed`), `response_text`, `citations_json` (`JSON`), `tool_used`, `approval_id`, `latency_ms`, `token_usage`, `trace_id` (indexed), `error_message`, `created_at` (indexed).

### `support_tickets`
- **PK**: `id` (`String(36)` UUID)
- **FKs**: `org_id` → `organizations.id`, `requester_id` → `employees.id`
- **Columns**: `ticket_number` (`TKT-...` or `PRV-...`, unique, indexed), `category`, `priority` (`low` | `medium` | `high` | `critical`), `status` (`open` | `in_progress` | `resolved` | `closed`), `subject`, `description`, `assigned_department`, `created_at`, `updated_at`.

### `approval_requests`
- **PK**: `id` (`String(36)` UUID)
- **FKs**: `org_id` → `organizations.id`, `requester_id` → `employees.id`, `reviewed_by` → `employees.id` (nullable)
- **Columns**: `ai_request_id`, `operation_type`, `resource_name`, `justification`, `payload_json`, `payload_hash` (SHA-256), `idempotency_key` (unique), `status` (`pending` | `approved` | `rejected` | `expired` | `executed`), `required_role`, `review_note`, `expires_at`, `reviewed_at`, `executed_at`, `created_at`.

### `tool_executions` & `audit_logs`
- **`tool_executions`**: `id`, `org_id`, `employee_id`, `ai_request_id`, `tool_name`, `idempotency_key`, `input_json`, `output_json`, `status` (`success` | `failed` | `timeout` | `denied`), `duration_ms`, `error_message`, `created_at`.
- **`audit_logs`**: `id`, `org_id`, `actor_id`, `actor_email`, `action`, `resource_type`, `resource_id`, `outcome` (`success` | `denied` | `error`), `details_json` (redacted), `trace_id`, `created_at`. Composite index: `ix_audit_org_created(org_id, created_at)`.

---

## 4. Migration Strategy & Transaction Handling

- **Current State**: `init_db()` in `backend/app/db/session.py` executes `CREATE EXTENSION IF NOT EXISTS vector` (on PostgreSQL) and `Base.metadata.create_all(bind=engine)` at startup. `backend/alembic.ini` and `backend/alembic/env.py` are configured, while `backend/alembic/versions/` is currently empty (**versioned Alembic migration scripts NOT YET GENERATED**).
- **Transactions**: Each request uses a scoped SQLAlchemy `Session` (`get_db()`). Approval execution (`process_approval_decision`) atomically creates the provisioning `SupportTicket` and transitions `ApprovalRequest.status` to `executed` in a single `db.commit()`.
