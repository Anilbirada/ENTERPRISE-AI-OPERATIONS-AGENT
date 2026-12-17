# AWS Monthly Cost Estimate (Staging / Small-Scale Production)

Estimated monthly operating cost in `us-east-1` (on-demand baseline, excluding external LLM API token usage):

| AWS Service | Sizing / Usage | Est. Monthly Cost (USD) |
|---|---|---|
| Amazon ECS Fargate (Backend + MCP) | 2 tasks × 0.5 vCPU, 1 GB RAM (24/7) | ~$36 – $45 |
| Amazon RDS PostgreSQL 16 (pgvector) | `db.t4g.micro` (Single-AZ, 20 GB gp3) | ~$13 – $16 |
| Application Load Balancer | 1 ALB + minimal LCU | ~$18 – $22 |
| Amazon S3 + CloudFront (Frontend + Docs) | < 10 GB storage, < 50 GB transfer | ~$1 – $3 |
| Amazon ECR | < 5 GB container images | ~$0.50 |
| AWS Secrets Manager | 4 secrets | ~$1.60 |
| Amazon CloudWatch Logs | ~5 GB/month ingestion | ~$3 – $5 |
| Route 53 + ACM | 1 hosted zone + free TLS cert | ~$0.50 |
| **Total Estimated Baseline** | | **~$74 – $93 / month** |

*Note: Switching RDS to Multi-AZ (`db.t4g.small`) and scaling ECS tasks to 1 vCPU / 2 GB RAM for high-availability production increases the estimate to ~$160 – $210/month.*
