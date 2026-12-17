# AWS Infrastructure Specification

| Component | AWS Service | Notes |
|---|---|---|
| Frontend | Amazon S3 + CloudFront | Static SPA hosting with TLS & edge caching |
| Backend API | Amazon ECS Fargate | `infra/aws/ecs-task-definition.json` (0.5–1 vCPU, 1–2 GB RAM) |
| MCP Server | Amazon ECS Fargate | Private subnet, internal Cloud Map service discovery |
| Database + Vector | Amazon RDS PostgreSQL 16 | `pgvector` extension enabled, Multi-AZ optional for HA |
| Document Storage | Amazon S3 | Encrypted bucket (SSE-S3/KMS) for uploaded policies |
| Container Registry | Amazon ECR | Private repositories for `backend`, `mcp_server`, `frontend` |
| Secrets | AWS Secrets Manager | `SECRET_KEY`, `DATABASE_URL`, `OPENAI_API_KEY`, `LANGFUSE_SECRET_KEY` |
| Monitoring | Amazon CloudWatch + Langfuse | Container logs, ALB 5xx alarms, LLM traces |
| DNS & TLS | Route 53 + ACM | Automated TLS 1.3 certificates |

**Approval Gate**: No billable AWS resources are provisioned without explicit user approval.
