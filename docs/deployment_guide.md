# Deployment Guide

## 1. Production Architecture Diagram

```mermaid
flowchart TD
    DNS["Route 53 + ACM TLS 1.3"] --> CF["CloudFront + S3 (frontend/dist)"]
    DNS --> ALB["Application Load Balancer"]
    subgraph VPC ["AWS Private Subnets"]
        ALB --> ECS_BE["ECS Fargate: backend/Dockerfile (:8000)"]
        ECS_BE --> ECS_MCP["ECS Fargate: mcp_server/Dockerfile"]
        ECS_BE --> RDS[("Amazon RDS PostgreSQL 16 + pgvector")]
        ECS_MCP --> RDS
        ECS_BE --> SM["AWS Secrets Manager"]
        ECS_BE --> CW["CloudWatch + Langfuse"]
    end
```

*Status Note*: Container definitions, Compose orchestration, CI/CD workflows, and ECS task definitions are implemented in the repository; live AWS cloud provisioning is **NOT IMPLEMENTED** and awaits user approval.

## 2. Containerized Local / Staging Deployment (Docker Compose)
- **Compose File**: `docker-compose.yml`
  - `postgres` (`pgvector/pgvector:pg16`, internal network only, `pg_isready` healthcheck)
  - `mcp_server` (`mcp_server/Dockerfile`, non-root `appuser`, internal network only)
  - `backend` (`backend/Dockerfile`, port `8000`, `/health` healthcheck)
  - `frontend` (`frontend/Dockerfile` + `frontend/nginx.conf`, port `3000:80`, proxies `/api/` and `/health` to `backend:8000`)

## 3. Environment Variables (`.env.example`)
- `APP_ENV=production` (disables dev seed accounts)
- `SECRET_KEY`, `DATABASE_URL`, `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`, `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` (stored in AWS Secrets Manager)
- `CORS_ORIGINS=https://your-domain.com`

## 4. CI/CD Pipeline (`.github/workflows/ci.yml`)
1. `quality-and-tests`: Python 3.12 + `pytest` + `.env`/`.db` tracking check.
2. `frontend-build`: Node 22 + `tsc -b && vite build`.
3. `docker-build-validation`: Builds `backend`, `mcp_server`, and `frontend` Docker images.
4. `deploy-staging`: Runs on `main` push using GitHub OIDC (`vars.AWS_ROLE_ARN`).
5. `deploy-production`: Protected by GitHub `production` Environment manual approval.

## 5. Rollback & Troubleshooting
- **ECS Rollback**: Revert the ECS Service to the previous Task Definition revision in AWS ECS Console/CLI.
- **Health Checks**: `GET /health` (liveness) and `GET /health/ready` (`SELECT 1` DB check).
