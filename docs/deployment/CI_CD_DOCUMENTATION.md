# CI/CD Documentation (GitHub Actions)

Workflow file: `.github/workflows/ci.yml`

## Pipeline Stages
1. **`quality-and-tests`**: Installs Python 3.12 dependencies, runs `pytest backend/tests/test_enterprise_ops.py -v`, and verifies no `.env` or `.db` files are tracked in Git.
2. **`frontend-build`**: Installs Node 22 packages and runs `tsc -b && vite build`.
3. **`docker-build-validation`**: Builds all 3 Docker images (`backend/Dockerfile`, `mcp_server/Dockerfile`, `frontend/Dockerfile`).
4. **`deploy-staging`**: Triggers on pushes to `main`, assumes AWS IAM role via GitHub OIDC (`vars.AWS_ROLE_ARN`).
5. **`deploy-production`**: Protected by GitHub `production` Environment requiring manual human approval before rollout.
