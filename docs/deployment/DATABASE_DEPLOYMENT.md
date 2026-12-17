# Database Deployment (PostgreSQL + pgvector)

- **Engine**: PostgreSQL 16 with `CREATE EXTENSION IF NOT EXISTS vector;`
- **Migrations**: Managed via Alembic (`backend/alembic.ini`, `backend/alembic/env.py`).
- **Connection Pooling**: SQLAlchemy `pool_pre_ping=True` with RDS Proxy or ECS-scoped connection pool.
- **Indexing**:
  - B-tree indexes on `org_id`, `email`, `ticket_number`, `status`, `created_at`.
  - `pgvector` cosine distance (`<=>`) vector search on `document_chunks.embedding`.
- **Network Security**: RDS placed in private subnets; Security Group allows TCP `5432` strictly from ECS Fargate task security groups.
- **Production Hygiene**: Development seed data (`seed_service.py`) is strictly disabled when `APP_ENV != "development"`.
