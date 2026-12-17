# Technology Stack Documentation

## 1. Frontend
| Technology | Version | Purpose & Location |
|---|---|---|
| React | `19.0.0` | Component-based SPA (`frontend/src/App.tsx`, `LoginView.tsx`) |
| TypeScript | `~5.7.2` | Strict static typing (`frontend/tsconfig.json`, `src/types/index.ts`) |
| Tailwind CSS | `4.0.0` (`@tailwindcss/vite`) | Clean white + gradient enterprise styling (`frontend/src/index.css`) |
| Vite | `6.0.5` | Dev server with `/api` proxy & production bundler (`frontend/vite.config.ts`) |
| Lucide React | `^0.469.0` | Enterprise iconography |

## 2. Backend
| Technology | Version | Purpose & Location |
|---|---|---|
| Python | `3.12.10` | Primary backend & MCP runtime |
| FastAPI | `0.115.6` | REST API framework & OpenAPI generation (`backend/app/main.py`) |
| Uvicorn | `0.34.0` | ASGI server |
| Pydantic / Settings | `2.10.4` / `2.7.1` | Request/response validation & env config (`schemas/api_schemas.py`, `core/config.py`) |
| pypdf / python-docx | `5.1.0` / `1.1.2` | PDF & DOCX text extraction (`backend/app/rag/ingestion.py`) |

## 3. Database
| Technology | Version | Purpose & Location |
|---|---|---|
| PostgreSQL + pgvector | `pg16` / `0.3.6` | Relational + vector storage (`docker-compose.yml`, `models/entities.py`) |
| SQLAlchemy | `2.0.36` | ORM & transaction management (`backend/app/db/session.py`) |
| Alembic | `1.14.0` | Schema migration framework (`backend/alembic.ini`) |
| psycopg[binary] | `3.2.3` | PostgreSQL driver |

## 4. AI/ML & Tool Protocol
| Technology | Version | Purpose & Location |
|---|---|---|
| LangGraph | `0.2.60` | Stateful multi-node agent workflow (`backend/app/agents/orchestrator.py`) |
| LangChain Core / OpenAI / Anthropic | `0.3.28` / `0.2.14` / `0.3.1` | Configurable LLM & embedding provider layer |
| MCP (`mcp`) | `1.2.0` | FastMCP server & tool schemas (`mcp_server/server.py`) |
| NumPy | `2.2.1` | Cosine similarity & local deterministic embeddings (`rag/embeddings.py`) |

## 5. Authentication, Testing, DevOps & Observability
| Category | Technology & Version | Location |
|---|---|---|
| Authentication | `pyjwt 2.10.1`, `bcrypt 4.2.1` | `backend/app/core/security.py` |
| Testing | `pytest 8.3.4`, `pytest-asyncio 0.25.0`, `httpx 0.28.1` | `backend/tests/test_enterprise_ops.py` |
| DevOps & Cloud | Docker (`backend/Dockerfile`, `frontend/Dockerfile`, `mcp_server/Dockerfile`), GitHub Actions, AWS ECS Fargate + RDS | `docker-compose.yml`, `.github/workflows/ci.yml`, `infra/aws/` |
| Observability | `langfuse 2.57.4` | `backend/app/agents/observability.py` |
