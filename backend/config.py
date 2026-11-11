from pathlib import Path
import os
import sys
import certifi
from dotenv import load_dotenv

# Base paths
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

# Ensure project root and backend dir are in sys.path
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

# Load .env from backend/ or project root
if (BACKEND_DIR / ".env").is_file():
    load_dotenv(BACKEND_DIR / ".env")
elif (PROJECT_ROOT / ".env").is_file():
    load_dotenv(PROJECT_ROOT / ".env")
else:
    load_dotenv()

# SSL certificate configuration
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

# Environment variables
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_FALLBACK_MODELS = [
    m.strip()
    for m in os.getenv(
        "GROQ_FALLBACK_MODELS",
        "llama-3.3-70b-versatile,llama-3.1-8b-instant",
    ).split(",")
    if m.strip()
]
GROQ_TPM_LIMIT = int(os.getenv("GROQ_TPM_LIMIT", "8000"))
DATABASE_URL = os.getenv("DATABASE_URL")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = (
    os.getenv("AVIATION_STACK_API_KEY")
    or os.getenv("AVIATIONSTACK_API_KEY")
)
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# LangSmith Observability & Tracing configuration
LANGSMITH_API_KEY = (
    os.getenv("LANGSMITH_API_KEY")
    or os.getenv("LANGCHAIN_API_KEY")
)
LANGSMITH_PROJECT = (
    os.getenv("LANGSMITH_PROJECT")
    or os.getenv("LANGCHAIN_PROJECT")
    or "Travel_Agent-travel-system"
)
LANGSMITH_ENDPOINT = (
    os.getenv("LANGSMITH_ENDPOINT")
    or os.getenv("LANGCHAIN_ENDPOINT")
    or "https://api.smith.langchain.com"
)
_tracing_env = os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2")
LANGSMITH_TRACING = (
    _tracing_env.lower() in ("true", "1", "yes")
    if _tracing_env is not None
    else bool(LANGSMITH_API_KEY)
)

# Export to process environment so LangChain/LangGraph internal tracers automatically activate
if LANGSMITH_TRACING and LANGSMITH_API_KEY:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = LANGSMITH_API_KEY
    os.environ["LANGSMITH_API_KEY"] = LANGSMITH_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = LANGSMITH_PROJECT
    os.environ["LANGSMITH_PROJECT"] = LANGSMITH_PROJECT
    os.environ["LANGCHAIN_ENDPOINT"] = LANGSMITH_ENDPOINT
    os.environ["LANGSMITH_ENDPOINT"] = LANGSMITH_ENDPOINT

# MCP Server & Local Persistence paths
WEATHER_SERVER_PATH = (
    PROJECT_ROOT / "custom_weather_mcp_server.py"
    if (PROJECT_ROOT / "custom_weather_mcp_server.py").is_file()
    else BACKEND_DIR / "custom_weather_mcp_server.py"
)
USERS_STORE_PATH = BACKEND_DIR / ".users_store.json"

# JWT Authentication & Router Rate Limiting configuration
JWT_SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY",
    "travel-agent-ai-dev-jwt-secret-change-in-production",
)
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
AUTH_RATE_LIMIT_PER_MIN = int(os.getenv("AUTH_RATE_LIMIT_PER_MIN", "5"))
API_RATE_LIMIT_PER_MIN = int(os.getenv("API_RATE_LIMIT_PER_MIN", "100"))


def get_formatted_database_url() -> str | None:
    """Format and return the database URL with SSL requirement if present."""
    if not DATABASE_URL:
        return None

    db_url = DATABASE_URL
    if "sslmode=" not in db_url:
        separator = "&" if "?" in db_url else "?"
        db_url = f"{db_url}{separator}sslmode=require"

    return db_url


def get_langsmith_run_url(run_id: str | None) -> str | None:
    """Generate a direct link to the LangSmith trace view for a run."""
    if not run_id or not LANGSMITH_API_KEY:
        return None
    return f"https://smith.langchain.com/o/default/projects/p/{LANGSMITH_PROJECT}?runId={run_id}"
