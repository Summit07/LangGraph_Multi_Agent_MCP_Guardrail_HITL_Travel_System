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
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.config import (
    STATIC_DIR,
    TEMPLATES_DIR,
)
from backend.routers import evaluation_router, health_router, tools_router, travel_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("Travel Agent.main")

# OpenAPI tags metadata for Swagger documentation
openapi_tags = [
    {
        "name": "Travel Planner",
        "description": "Multi-Agent travel planning, dynamic supervisor routing, and Human-in-the-Loop review endpoints.",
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
    {
        "name": "Frontend",
        "description": "Web user interface and static asset serving.",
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
)

# Mount static files
if STATIC_DIR.is_dir():
    app.mount(
        "/static",
        StaticFiles(directory=str(STATIC_DIR)),
        name="static",
    )
    logger.info("Mounted static files from %s", STATIC_DIR)
else:
    logger.warning("Static directory not found at %s", STATIC_DIR)

# Configure Jinja2 templates
templates: Jinja2Templates | None = None
if TEMPLATES_DIR.is_dir():
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    logger.info("Configured Jinja2 templates from %s", TEMPLATES_DIR)
else:
    logger.warning("Templates directory not found at %s", TEMPLATES_DIR)

# Register API routers
app.include_router(travel_router)
app.include_router(tools_router)
app.include_router(evaluation_router)
app.include_router(health_router)


# Web frontend route
@app.get("/", response_class=HTMLResponse, tags=["Frontend"], summary="Travel Agent Web Interface")
async def home(request: Request):
    """Renders the interactive Travel Agent AI travel planner web page."""
    if templates and (TEMPLATES_DIR / "index.html").is_file():
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={},
        )
    return HTMLResponse(
        content=(
            "<h1>Travel Agent AI API</h1>"
            "<p>API is running. Visit <a href='/docs'>/docs</a> for Swagger documentation.</p>"
        )
    )


@app.get("/favicon.ico", tags=["Frontend"], summary="Favicon")
async def favicon():
    """Favicon endpoint."""
    return JSONResponse(content={})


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
