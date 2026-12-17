# Security Policy

## Reporting a Vulnerability
Do not open public GitHub issues for security vulnerabilities. Report vulnerabilities privately to the repository maintainer with steps to reproduce and potential impact.

## Security Design Principles
- Never commit API keys, JWT secrets, passwords, or `.env` files.
- All privileged operations and sensitive system access requests require backend-verified human approval; AI-generated responses never bypass RBAC or approval checks.
- See [docs/security.md](docs/security.md) for full details on authentication, authorization, guardrails, and audit logging.
