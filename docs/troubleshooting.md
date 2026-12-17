# Troubleshooting Guide

## 1. PowerShell `npm.ps1` Execution Policy Error
- **Symptom**: `npm : File ... npm.ps1 cannot be loaded because running scripts is disabled on this system.`
- **Fix**: Use `npm.cmd` (e.g., `npm.cmd install`, `npm.cmd run dev`, `npm.cmd run build`) instead of `npm`.

## 2. `ModuleNotFoundError: No module named 'mcp_server'` on `uvicorn` Startup
- **Cause**: Running `uvicorn` with `--app-dir backend` sets `sys.path[0]` to `backend/`.
- **Status**: Fixed in `backend/app/services/mcp_service.py` (`ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent`). Ensure you start from the repository root.

## 3. Docker Desktop Fails to Start / Low `C:` Disk Space
- **Symptom**: `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` or WSL disk errors.
- **Fix**: Start Docker Desktop and ensure `C:` has sufficient free space (or move Docker Desktop's WSL2 data directory to `E:`).

## 4. `401 Unauthorized` or `403 Forbidden` on API Calls
- **401**: Missing/expired JWT (`ACCESS_TOKEN_EXPIRE_MINUTES=60`). Re-authenticate via `/api/v1/auth/login`.
- **403**: Insufficient role (e.g., `employee` calling `/api/v1/operations/audit-logs`, or requester attempting to approve their own `ApprovalRequest`).

## 5. RAG Returns "Could not find an approved company policy"
- **Cause**: No active chunks exceeded `RAG_MIN_SIMILARITY` (`0.18`).
- **Fix**: Upload the policy via **Knowledge Base** (requires Admin role) or check `documents.is_active`.
