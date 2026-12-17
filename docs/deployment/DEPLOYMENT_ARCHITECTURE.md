# Deployment Architecture

## Target Production Topology (AWS)
```
Users (HTTPS / TLS 1.3)
   |
   +--> Route 53 DNS --> CloudFront + S3 (React + TypeScript SPA)
   |
   +--> Application Load Balancer (ACM TLS)
           |
           v
      ECS Fargate: FastAPI Backend (Private Subnet)
           |
           +--> ECS Fargate: MCP Server (Internal Service Discovery)
           +--> Amazon RDS PostgreSQL 16 + pgvector (Private Subnet)
           +--> Amazon S3 (Uploaded Policy Documents)
           +--> AWS Secrets Manager (JWT Secret, DB URL, LLM Keys)
           +--> Langfuse + CloudWatch (Observability & Logs)
```

## Design Principles
- **Network Isolation**: PostgreSQL (RDS) and MCP Server have no public IP or internet ingress.
- **Zero Static Secrets**: ECS tasks use IAM Task Execution Roles + Secrets Manager; GitHub Actions uses OIDC IAM role assumption.
- **Stateless Compute**: FastAPI and React containers are stateless and horizontally scalable.
