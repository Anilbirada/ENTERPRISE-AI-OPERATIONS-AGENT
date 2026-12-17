# GitHub Integration & Branching Strategy

- **Repository**: `https://github.com/Anilbirada/ENTERPRISE-AI-OPERATIONS-AGENT`
- **Default Branch**: `main` (contains `3459162 Initial commit`)
- **Deployment Branch**: `deploy/enterprise-ai-ops` (created from `origin/main` without force-pushing or overwriting `main`)

## Pre-Push Hygiene Checklist
1. `.gitignore` excludes `.env`, `.venv/`, `node_modules/`, `*.db`, `*.sqlite3`, `frontend/dist/`.
2. Automated CI check fails if any `.env` or `.db` file is tracked in Git.
3. All code changes are verified with `pytest` and `npm run build` before pushing.
4. Merge `deploy/enterprise-ai-ops` into `main` via Pull Request after review.
