# Deployment Runbook

## Pre-Deployment Checklist
1. Confirm `pytest` and `npm run build` pass on `deploy/enterprise-ai-ops`.
2. Merge PR into `main` to trigger GitHub Actions CI.
3. Verify AWS Secrets Manager contains `SECRET_KEY`, `DATABASE_URL`, `OPENAI_API_KEY`, and `LANGFUSE_SECRET_KEY`.
4. Confirm `APP_ENV=production` (never `development`).

## Deployment Steps
1. Push container images to Amazon ECR (`backend`, `mcp_server`, `frontend` or S3+CloudFront sync).
2. Run Alembic database migrations (`alembic upgrade head`) against RDS PostgreSQL.
3. Deploy to **Staging** via GitHub Actions `deploy-staging`.
4. Run smoke tests (`/health`, `/health/ready`, login, RAG query, ticket creation, approval flow).
5. Approve **Production** deployment gate in GitHub Environments.
6. Monitor CloudWatch logs, ALB 5xx rate, and Langfuse traces for 15 minutes post-rollout.
