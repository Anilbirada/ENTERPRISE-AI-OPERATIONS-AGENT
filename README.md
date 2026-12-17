# Enterprise AI Operations Agent

![Python](https://img.shields.io/badge/Python-3.12.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115.6-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19.0.0-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7.2-3178C6?logo=typescript&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2.60-1C3C3C)
![MCP](https://img.shields.io/badge/MCP-1.2.0-4F46E5)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector-4169E1?logo=postgresql&logoColor=white)

An enterprise-grade, multi-agent AI Operations platform built with **FastAPI**, **LangGraph**, **Retrieval-Augmented Generation (RAG)**, **PostgreSQL + pgvector**, **Model Context Protocol (MCP)**, and **React + TypeScript + Tailwind CSS**.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Business Problem](#business-problem)
3. [Proposed Solution](#proposed-solution)
4. [Project Objectives](#project-objectives)
5. [Key Features](#key-features)
6. [Major Application Modules](#major-application-modules)
7. [System Architecture Overview](#system-architecture-overview)
8. [Technology Stack](#technology-stack)
9. [Application Workflow](#application-workflow)
10. [Database Overview](#database-overview)
11. [Security Features](#security-features)
12. [Installation Instructions](#installation-instructions)
13. [Environment Configuration](#environment-configuration)
14. [Development Commands](#development-commands)
15. [Testing Instructions](#testing-instructions)
16. [Deployment Instructions](#deployment-instructions)
17. [Repository Structure](#repository-structure)
18. [Documentation Directory](#documentation-directory)
19. [Future Roadmap](#future-roadmap)
20. [Contribution Guidelines](#contribution-guidelines)
21. [License](#license)

---

## Project Overview

The **Enterprise AI Operations Agent** automates internal employee support across HR, IT, Finance, Administration, and Security. Employees interact with a unified AI Assistant that classifies intent, searches verified corporate policy documents via semantic retrieval, executes authorized enterprise tools through an MCP server, and enforces **backend-verified Human-in-the-Loop (HITL) approvals** before any sensitive access or privileged action is executed.

---

## Business Problem

Enterprise internal operations teams face recurring bottlenecks:
- **Fragmented Knowledge**: HR, IT, Finance, and Facilities policies live across disconnected PDFs, DOCX files, and handbooks.
- **Manual Ticket Triage**: Employees open unstructured requests that require manual routing to IT or Admin queues.
- **Security Risks in AI Automation**: Naive AI chatbots risk prompt injection, hallucinated policy answers, or unauthorized privilege escalation if LLMs can directly invoke backend actions.

---

## Proposed Solution

A defense-in-depth, modular AI operations platform:
- **LangGraph Orchestrator** routes requests deterministically across security guardrails, RAG policy retrieval, and MCP tool execution.
- **RAG Knowledge Engine** ingests PDF, DOCX, TXT, and MD documents, sanitizes untrusted directives, chunks text, and performs cosine similarity search with strict minimum-similarity thresholds and source citations.
- **Authorized MCP Tool Layer** exposes 6 typed, Pydantic-validated tools with independent RBAC, execution timeouts, idempotency keys, and audit logging.
- **Backend-Enforced Approval Gate** requires a human manager or administrator to approve sensitive access requests—verified via SHA-256 payload hashing, expiration checks, and duplicate-execution locks.

---

## Project Objectives

1. Answer employee policy questions accurately with verifiable source citations and refuse unsupported answers.
2. Automate IT/HR/Admin support ticket creation and status tracking.
3. Enforce mandatory human manager approval for sensitive system access requests.
4. Block unauthorized privilege-escalation or approval-bypass attempts and record full audit trails.
5. Provide a clean, responsive 10-view React + TypeScript enterprise portal with role-based navigation.

---

## Key Features

- **Natural-Language AI Assistant** powered by LangGraph (`StateGraph`) with configurable OpenAI, Anthropic, or deterministic local fallback providers.
- **Multi-Format RAG Ingestion** supporting `.pdf`, `.docx`, `.txt`, and `.md` with prompt-injection sanitization.
- **6 Validated MCP Tools**: `search_policy`, `create_support_ticket`, `search_employee`, `get_ticket_status`, `submit_access_request`, and `get_request_details`.
- **Human-in-the-Loop Approvals** with self-approval prevention, expiration (`APPROVAL_EXPIRATION_HOURS`), payload hash verification, and `409 Conflict` duplicate-execution protection.
- **10 Enterprise UI Views**: Employee Dashboard, AI Assistant, Request History, Ticket Management, Knowledge Base Management, Manager Approvals, Admin Dashboard, Tool Management, Audit Logs, and AI Monitoring.
- **Observability & Redaction**: Langfuse trace integration, latency/token tracking, and automatic log redaction for bearer tokens, API keys, passwords, and SSNs.

---

## Major Application Modules

| Module | Location | Responsibility |
|---|---|---|
| FastAPI Core & API v1 | `backend/app/api/v1/` | REST endpoints for auth, agent, knowledge, tickets, approvals, and operations |
| LangGraph Orchestrator | `backend/app/agents/orchestrator.py` | Stateful multi-node workflow: Guardrail → Intent → RAG/Tool → Response |
| Security Guardrails | `backend/app/agents/guardrails.py` | Blocks bypass/privilege-escalation and prompt-injection patterns |
| RAG Pipeline | `backend/app/rag/` | Text extraction, chunking, embedding generation, and pgvector/cosine search |
| MCP Server & Executor | `mcp_server/`, `backend/app/services/mcp_service.py` | Standalone FastMCP server + in-process validated tool executor |
| Approval Engine | `backend/app/services/approval_service.py` | Manager/Admin approval validation, expiration, and atomic provisioning |
| React Enterprise UI | `frontend/src/` | TypeScript SPA with Tailwind CSS v4 and role-aware navigation |

---

## System Architecture Overview

```mermaid
flowchart TD
    U["Employee / Manager / Admin"] --> FE["React + TypeScript SPA (Vite / Nginx)"]
    FE -->|"HTTPS + JWT"| API["FastAPI Backend + Rate Limiter"]
    API --> AUTH["JWT Auth & RBAC"]
    AUTH --> LG["LangGraph Orchestrator"]
    LG --> GUARD["Security Guardrails"]
    GUARD -->|"Blocked"| AUDIT["Audit Logs & Denied Response"]
    GUARD -->|"Allowed"| IC["Intent & Department Classifier"]
    IC -->|"policy_question"| RAG["RAG Agent (search_policy)"]
    IC -->|"ticket / access / lookup"| TOOL["Tool Agent (MCP Executor)"]
    RAG --> PGV[("PostgreSQL 16 + pgvector")]
    TOOL --> MCP["MCP Server (6 Typed Tools)"]
    MCP --> PGV
    TOOL -->|"Sensitive Access"| HITL["Pending Approval Queue"]
    HITL -->|"Manager Approves"| EXEC["Verified Execution + Audit"]
```

For detailed architecture diagrams (System Context, Component, Data Flow, Deployment, and Security), see [docs/architecture.md](docs/architecture.md).

---

## Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend | React, TypeScript, Tailwind CSS, Vite | React `19.0.0`, TS `~5.7.2`, Tailwind `4.0.0`, Vite `6.0.5` |
| Backend | Python, FastAPI, Uvicorn, Pydantic | Python `3.12.10`, FastAPI `0.115.6`, Pydantic `2.10.4` |
| AI & Orchestration | LangGraph, LangChain Core/OpenAI/Anthropic | LangGraph `0.2.60`, LangChain Core `0.3.28` |
| Tool Protocol | Model Context Protocol (`mcp`) | `1.2.0` |
| Database & Vector | PostgreSQL 16 + `pgvector`, SQLAlchemy, Alembic | SQLAlchemy `2.0.36`, `pgvector 0.3.6`, Alembic `1.14.0` |
| Auth & Security | PyJWT, bcrypt, custom sliding-window limiter | PyJWT `2.10.1`, bcrypt `4.2.1` |
| Observability | Langfuse | `2.57.4` |
| Testing | pytest, pytest-asyncio, httpx | pytest `8.3.4` |

---

## Application Workflow

1. **Authenticate**: User logs in via `POST /api/v1/auth/login` and receives a signed JWT.
2. **Submit Request**: User sends a natural-language query to `POST /api/v1/agent/query`.
3. **Guardrail Check**: LangGraph evaluates the query for privilege-escalation or bypass patterns.
4. **Intent & Routing**: Requests route either to the **RAG Agent** (`search_policy`) or **Tool Agent** (`create_support_ticket`, `submit_access_request`, `get_ticket_status`, `search_employee`).
5. **Approval Gate**: Sensitive access requests remain `pending_approval` until a Manager/Admin approves via `POST /api/v1/approvals/{id}/approve`.
6. **Audit & Trace**: Every execution is recorded in `ai_requests`, `tool_executions`, `audit_logs`, and optionally Langfuse.

---

## Database Overview

- **Production Target**: PostgreSQL 16 with `pgvector` extension (`pgvector/pgvector:pg16`).
- **Development/Test Support**: SQLite fallback via SQLAlchemy `EmbeddingVector` `TypeDecorator`.
- **Core Tables**: `organizations`, `employees`, `documents`, `document_chunks`, `ai_requests`, `support_tickets`, `approval_requests`, `tool_executions`, `audit_logs`.

See [docs/database_architecture.md](docs/database_architecture.md) for the complete ERD and schema specification.

---

## Security Features

- **JWT Authentication + bcrypt** password hashing.
- **Role-Based Access Control (RBAC)** across 5 roles: `employee`, `manager`, `it_admin`, `hr_admin`, `super_admin`.
- **Multi-Tenant Organization Isolation** (`org_id` scoped queries).
- **Prompt-Injection & Bypass Guardrails** on both user queries and uploaded documents.
- **Backend-Verified Approvals** (SHA-256 payload integrity check, self-approval block, expiration, idempotency).
- **Log & Audit Redaction** for secrets, bearer tokens, API keys, and SSNs.

See [docs/security.md](docs/security.md) for implemented controls and recommended hardening.

---

## Installation Instructions

### Prerequisites
- Python `3.12+`
- Node.js `20+` (tested on `v26.7.0`)
- Docker Desktop (optional, for PostgreSQL + pgvector containers)

### Quick Setup
```powershell
git clone https://github.com/Anilbirada/ENTERPRISE-AI-OPERATIONS-AGENT.git
cd ENTERPRISE-AI-OPERATIONS-AGENT

# Backend virtual environment
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# Frontend dependencies
cd frontend
npm.cmd install
cd ..
```

---

## Environment Configuration

Copy `.env.example` to `.env` for local overrides (never commit `.env`):
- `APP_ENV`: `development` or `production` (dev seed accounts are only created when `APP_ENV=development`).
- `DATABASE_URL`: `sqlite:///./enterprise_ai_ops.db` (local) or `postgresql+psycopg://...` (PostgreSQL + pgvector).
- `LLM_PROVIDER`: `local_fallback`, `openai`, or `anthropic`.
- `LANGFUSE_ENABLED`: `false` or `true`.

---

## Development Commands

```powershell
# Start Backend (port 8000)
backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000

# Start Frontend (port 5173)
cd frontend; npm.cmd run dev -- --port 5173

# Start Full Docker Stack (PostgreSQL + pgvector + MCP + Backend + Frontend)
docker compose up --build -d
```

---

## Testing Instructions

```powershell
# Backend automated test suite (9 tests covering RBAC, RAG, MCP, Approvals, Security, Failures)
backend\.venv\Scripts\python.exe -m pytest backend\tests\test_enterprise_ops.py -v

# Frontend TypeScript check & production build
cd frontend; npm.cmd run build
```

Verified results: **9/9 backend tests passed**; **frontend `tsc -b && vite build` passed with 0 errors**.

---

## Deployment Instructions

See [docs/deployment_guide.md](docs/deployment_guide.md) and [docs/deployment/DEPLOYMENT_RUNBOOK.md](docs/deployment/DEPLOYMENT_RUNBOOK.md) for Docker Compose, GitHub Actions CI/CD (`.github/workflows/ci.yml`), and AWS ECS Fargate + RDS PostgreSQL (`pgvector`) deployment instructions.

---

## Repository Structure

```text
ENTERPRISE-AI-OPERATIONS-AGENT/
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── .github/workflows/ci.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/env.py
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config, logging_config, security
│   │   ├── db/            # SQLAlchemy session & init_db
│   │   ├── models/        # ORM entities + EmbeddingVector
│   │   ├── schemas/       # Pydantic v2 API contracts
│   │   ├── rag/           # embeddings, ingestion, retriever
│   │   ├── agents/        # orchestrator, guardrails, observability
│   │   ├── services/      # mcp_service, approval_service, audit_service, seed_service
│   │   └── api/v1/        # auth, agent, knowledge, tickets, approvals, operations
│   └── tests/             # pytest integration & scenario tests
├── mcp_server/
│   ├── Dockerfile
│   ├── schemas.py
│   └── server.py
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── src/
│       ├── App.tsx
│       ├── api/client.ts
│       ├── components/LoginView.tsx
│       └── types/index.ts
├── infra/aws/ecs-task-definition.json
└── docs/
    ├── architecture.md
    ├── database_architecture.md
    ├── workflow_documentation.md
    ├── module_documentation.md
    ├── api_documentation.md
    ├── security.md
    ├── technology_stack.md
    ├── installation_guide.md
    ├── deployment_guide.md
    ├── testing_documentation.md
    ├── troubleshooting.md
    ├── operations_runbook.md
    ├── decisions/         # Architecture Decision Records (ADRs)
    └── deployment/        # Cloud, cost, and environment reports
```

---

## Documentation Directory

- [System Architecture](docs/architecture.md)
- [Database Architecture](docs/database_architecture.md)
- [Workflow Documentation](docs/workflow_documentation.md)
- [Module Documentation](docs/module_documentation.md)
- [API Documentation](docs/api_documentation.md)
- [Security Documentation](docs/security.md)
- [Technology Stack](docs/technology_stack.md)
- [Installation Guide](docs/installation_guide.md)
- [Deployment Guide](docs/deployment_guide.md)
- [Testing Documentation](docs/testing_documentation.md)
- [Troubleshooting Guide](docs/troubleshooting.md)
- [Operations Runbook](docs/operations_runbook.md)
- [Architecture Decision Records](docs/decisions/ADR-0001.md)

---

## Future Roadmap

- Generate and version initial Alembic migration scripts in `backend/alembic/versions/` for production RDS rollouts.
- Add Amazon S3 object storage integration for original uploaded policy files (currently extracted and chunked directly into the database).
- Provision AWS ECS Fargate + RDS PostgreSQL (`pgvector`) + ALB staging and production environments.
- Add dedicated frontend unit/E2E tests (Vitest / Playwright).

---

## Contribution Guidelines

See [CONTRIBUTING.md](CONTRIBUTING.md) for branching, testing, and code-review standards.

---

## License

No `LICENSE` file is currently present in this repository. All rights reserved by the repository owner until an explicit open-source or commercial license is added.
