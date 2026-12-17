# Laptop Environment Inspection Report

## Hardware & OS
- **OS**: Microsoft Windows 11 Home Single Language (10.0.26300)
- **CPU**: 11th Gen Intel(R) Core(TM) i3-1115G4 @ 3.00GHz (AMD64)
- **RAM**: 7.70 GB total (~0.94 GB free during active dev session)
- **Disk**:
  - `C:`: 0.24 GB free / 143.05 GB total (**Critical: low disk space**)
  - `E:`: 302.24 GB free / 331.23 GB total (Workspace hosted here)

## Installed Tooling
| Tool | Status | Path / Version |
|---|---|---|
| Python | Installed | `3.12.10` |
| Node.js / npm | Installed | `v26.7.0` / `npm.cmd 11.19.0` |
| Git | Installed | `C:\Program Files\Git\cmd\git.exe` |
| Docker Desktop | Installed (Daemon stopped) | `29.9.3` |
| WSL2 | Installed (`Ubuntu-22.04`, `docker-desktop` stopped) | WSL v2 |
| VS Code | Installed | `code.cmd` |
| GitHub CLI (`gh`) | Not installed | Optional for PR automation |
| AWS CLI (`aws`) | Not installed | Required for manual AWS CLI deploys |
| `psql` | Not installed | Handled via `pgvector/pgvector:pg16` container |

## Minimum Recommendations
1. **Free space on `C:`** (or relocate Docker Desktop WSL2 disk to `E:`) before starting Docker Desktop containers.
2. **Install AWS CLI v2** (`winget install Amazon.AWSCLI`) when ready to provision AWS resources.
3. Keep heavy workloads in AWS ECS/RDS rather than running full multi-container stacks continuously on 8 GB RAM.
