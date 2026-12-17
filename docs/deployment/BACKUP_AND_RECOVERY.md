# Backup and Recovery Procedures

## Database (Amazon RDS PostgreSQL + pgvector)
- **Automated Backups**: Enable 14-day automated daily snapshots + Point-In-Time Recovery (PITR) transaction logs.
- **Encryption**: AES-256 KMS encryption at rest; snapshot sharing restricted.
- **Manual Backup**:
  ```bash
  pg_dump -Fc "$DATABASE_URL" > eaio_backup_$(date +%F).dump
  ```
- **Restore**:
  ```bash
  pg_restore --clean --if-exists -d "$DATABASE_URL" eaio_backup_YYYY-MM-DD.dump
  ```

## Document Storage (Amazon S3)
- Enable S3 Versioning and Cross-Region Replication (if required by compliance).

## Application Rollback
- ECS Fargate retains previous Task Definition revisions. Roll back by updating the ECS Service to the previous known-good task revision and invalidating CloudFront cache if frontend assets changed.
