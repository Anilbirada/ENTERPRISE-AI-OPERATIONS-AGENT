# Docker Setup & Container Architecture

## Containers
1. **PostgreSQL + pgvector**: `pgvector/pgvector:pg16` on `internal_net` only (not exposed publicly).
2. **MCP Server**: `mcp_server/Dockerfile` running as non-root `appuser` on `internal_net`.
3. **Backend API**: `backend/Dockerfile` running Uvicorn (`app.main:app`) on port `8000` with `/health` healthcheck.
4. **Frontend**: `frontend/Dockerfile` (multi-stage Node 22 build + Nginx 1.27) on port `80`.

## Local Execution
```powershell
docker compose up --build -d
docker compose ps
docker compose down
```
Note: On laptops with low `C:` space, ensure Docker Desktop's WSL2 virtual disk has sufficient space or is relocated to `E:` before starting containers.
