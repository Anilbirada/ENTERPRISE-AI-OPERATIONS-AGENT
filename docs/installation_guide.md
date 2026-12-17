# Development and Installation Guide

## 1. Prerequisites
- **Python**: `3.12+` (verified on `3.12.10`)
- **Node.js & npm**: `20+` (verified on `v26.7.0` / `npm 11.19.0`)
- **Git**: `2.x+`
- **Docker Desktop** (optional, required for running PostgreSQL 16 + `pgvector` locally via Compose)

## 2. Clone & Install Dependencies
```powershell
git clone https://github.com/Anilbirada/ENTERPRISE-AI-OPERATIONS-AGENT.git
cd ENTERPRISE-AI-OPERATIONS-AGENT

# 1. Create Python virtual environment and install backend dependencies
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# 2. Install frontend dependencies (use npm.cmd if PowerShell execution policy blocks npm.ps1)
cd frontend
npm.cmd install
cd ..
```

## 3. Environment Setup
1. Copy `.env.example` to `.env` if overriding defaults:
   - Default `DATABASE_URL` in `config.py` is `sqlite:///./enterprise_ai_ops.db` so local dev works out of the box without Docker.
   - To use PostgreSQL + `pgvector`, set `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/enterprise_ai_ops`.

## 4. Run Locally
```powershell
# Terminal 1: Start FastAPI backend (port 8000)
backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000

# Terminal 2: Start React Vite frontend (port 5173)
cd frontend
npm.cmd run dev -- --port 5173
```
Access the UI at `http://localhost:5173` and Swagger API docs at `http://localhost:8000/docs`.

## 5. Run Tests & Production Build
```powershell
# Backend test suite
backend\.venv\Scripts\python.exe -m pytest backend\tests\test_enterprise_ops.py -v

# Frontend TypeScript check & production bundle
cd frontend
npm.cmd run build
```
