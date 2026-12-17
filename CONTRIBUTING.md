# Contributing Guidelines

Thank you for contributing to the **Enterprise AI Operations Agent**.

## Branching & Pull Requests
1. Create feature or fix branches from `main` (e.g., `feat/my-feature`, `fix/ticket-status`).
2. Keep commits focused and descriptive.
3. Never commit `.env`, database files (`*.db`, `*.sqlite3`), virtual environments, or secrets.

## Verification Before Opening a PR
1. Run the backend test suite:
   ```powershell
   backend\.venv\Scripts\python.exe -m pytest backend\tests\test_enterprise_ops.py -v
   ```
2. Run the frontend TypeScript check and build:
   ```powershell
   cd frontend; npm.cmd run build
   ```
3. Ensure all documentation in `docs/` stays aligned with any API, schema, or workflow changes.
