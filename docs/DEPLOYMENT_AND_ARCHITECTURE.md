# Enterprise AI Operations Agent — Deployment, Database & Operations Runbook

## 1. Environment Variables
See `.env.example` for all supported variables:
- `APP_ENV`: `development` or `production` (dev seed data is strictly disabled when `APP_ENV != development`).
- `SECRET_KEY`: 32+ byte random signing secret for JWTs (stored in AWS Secrets Manager in production).
- `DATABASE_URL`: PostgreSQL + `pgvector` connection string (`postgresql+psycopg://...`).
- `LLM_PROVIDER`: `openai`, `anthropic`, or `local_fallback`.
- `LANGFUSE_ENABLED`: `true` to emit agent traces to Langfuse.

## 2. Local Development
1. Backend:
   ```powershell
   backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000
   ```
2. Frontend:
   ```powershell
   cd frontend
   npm.cmd run dev
   ```
3. Full Stack with PostgreSQL + pgvector:
   ```powershell
   docker compose up --build
   ```

## 3. Database Migrations & Backups
- Alembic configuration lives in `backend/alembic.ini` and `backend/alembic/env.py`.
- Production PostgreSQL (AWS RDS) should enable automated daily snapshots (7–35 day retention) and Point-In-Time Recovery (PITR).
- Manual backup: `pg_dump -Fc "$DATABASE_URL" > backup_$(date +%F).dump`
- Restore: `pg_restore -d "$DATABASE_URL" backup_YYYY-MM-DD.dump`

## 4. AWS Production Architecture
- **Compute**: AWS ECS Fargate (`infra/aws/ecs-task-definition.json`) behind an Application Load Balancer with TLS 1.3.
- **Database**: Amazon RDS for PostgreSQL 16 with `pgvector` extension enabled in private subnets.
- **Secrets**: AWS Secrets Manager (`SECRET_KEY`, `DATABASE_URL`, `OPENAI_API_KEY`, `LANGFUSE_SECRET_KEY`).
- **Health Checks**: `/health` (liveness) and `/health/ready` (database connectivity).
