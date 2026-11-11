import logging
import os
import sys
from pathlib import Path
import asyncio
import nest_asyncio

# Ensure both project root and backend directory are in sys.path
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

for _p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Apply nest_asyncio to allow sync agent graph nodes to call async MCP tools
nest_asyncio.apply()

# Compatibility fix for Python 3.12+ loop_factory with nest_asyncio and uvicorn
_nest_run = asyncio.run
def _safe_asyncio_run(main, *, debug=None, loop_factory=None, **kwargs):
    if debug is None:
        return _nest_run(main, **kwargs)
    return _nest_run(main, debug=debug, **kwargs)

asyncio.run = _safe_asyncio_run

import uvicorn
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import (
    auth_router,
    evaluation_router,
    health_router,
    tools_router,
    travel_router,
)
from backend.services.rate_limiter import api_rate_limiter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("Travel Agent.main")

# OpenAPI tags metadata for Swagger documentation
openapi_tags = [
    {
        "name": "Authentication",
        "description": "JWT signup, login, and profile endpoints (rate limited at 5 req/min).",
    },
    {
        "name": "Travel Planner",
        "description": "Multi-Agent travel planning, dynamic supervisor routing, and Human-in-the-Loop review endpoints (JWT protected, 100 req/min).",
    },
    {
        "name": "MCP & Specialist Tools",
        "description": "Direct endpoints for OpenWeather, Tavily Search, AviationStack, and destination extraction MCP tools.",
    },
    {
        "name": "Ragas Evaluation",
        "description": "RAG and agent pipeline evaluation endpoints powered by Ragas metrics and LangSmith trace observability.",
    },
    {
        "name": "System & Health",
        "description": "System health checks, environment diagnostics, and architecture specifications.",
    },
]

# Initialize FastAPI application
app = FastAPI(
    title="Travel_Agent AI API",
    description=(
        "## LangGraph Multi-Agent Travel Planner\n\n"
        "A production-ready Multi-Agent Travel Planner featuring:\n"
        "- **Supervisor Agent**: Intelligently parses user constraints and selects necessary specialist agents.\n"
        "- **Input Guardrails**: Validates and protects the system against off-topic or malicious prompts.\n"
        "- **Specialist Agents**: Flight Agent (AviationStack), Hotel Agent (Tavily), Weather Agent (OpenWeather), Budget Analyst, and Itinerary Agent.\n"
        "- **Human-in-the-Loop (HITL)**: Interrupts workflow execution to present a draft itinerary for review or revision before final generation.\n"
        "- **Model Context Protocol (MCP)**: Communicates with external domain tools via standardized MCP interfaces.\n"
        "- **PostgreSQL State Persistence**: Resilient checkpointing for session persistence with automatic in-memory fallback."
    ),
    version="2.0.0",
    openapi_tags=openapi_tags,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Enable Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"],
)

# Register API routers
app.include_router(auth_router)
app.include_router(travel_router)
app.include_router(tools_router)
app.include_router(evaluation_router)
app.include_router(health_router)


@app.get(
    "/",
    tags=["System & Health"],
    summary="API Root",
    dependencies=[Depends(api_rate_limiter)],
)
async def root():
    """Root endpoint returning API metadata and documentation links."""
    return {
        "name": "Travel_Agent AI API",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
    }


if __name__ == "__main__":
    current_cwd = Path.cwd().resolve()
    # If launched from inside the backend directory, use 'main:app', otherwise 'backend.main:app'
    app_module = "main:app" if current_cwd == BACKEND_DIR else "backend.main:app"

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    reload_flag = os.getenv("RELOAD", "true").lower() in ("true", "1", "yes")

    logger.info("Starting Travel_Agent AI server on http://%s:%d (docs: http://%s:%d/docs)", host, port, host, port)
    uvicorn.run(
        app_module,
        host=host,
        port=port,
        reload=reload_flag,
    )
