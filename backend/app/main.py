from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import agent, approvals, auth, knowledge, operations, tickets
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.db.session import SessionLocal, engine, init_db
from app.services.seed_service import seed_development_data

logger = configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Initializing Enterprise AI Operations Agent (%s)", settings.APP_ENV)
    init_db()
    with SessionLocal() as db:
        seed_development_data(db)
    yield
    logger.info("Shutting down Enterprise AI Operations Agent")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Production-grade Enterprise AI Operations Agent with LangGraph, RAG, pgvector, MCP, and Human-in-the-Loop Approvals.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.error("Unhandled application error: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please contact support."},
    )


@app.get("/health", tags=["Health"])
def health_live():
    return {"status": "ok", "service": settings.APP_NAME, "environment": settings.APP_ENV}


@app.get("/health/ready", tags=["Health"])
def health_ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable: {exc}",
        ) from exc


app.include_router(auth.router, prefix="/api/v1")
app.include_router(agent.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(tickets.router, prefix="/api/v1")
app.include_router(approvals.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
