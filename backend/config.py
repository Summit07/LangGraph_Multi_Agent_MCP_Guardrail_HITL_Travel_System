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
DATABASE_URL = os.getenv("DATABASE_URL")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = (
    os.getenv("AVIATION_STACK_API_KEY")
    or os.getenv("AVIATIONSTACK_API_KEY")
)
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Resource paths
STATIC_DIR = PROJECT_ROOT / "static" if (PROJECT_ROOT / "static").is_dir() else BACKEND_DIR / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates" if (PROJECT_ROOT / "templates").is_dir() else BACKEND_DIR / "templates"
WEATHER_SERVER_PATH = (
    PROJECT_ROOT / "custom_weather_mcp_server.py"
    if (PROJECT_ROOT / "custom_weather_mcp_server.py").is_file()
    else BACKEND_DIR / "custom_weather_mcp_server.py"
)


def get_formatted_database_url() -> str | None:
    """Format and return the database URL with SSL requirement if present."""
    if not DATABASE_URL:
        return None

    db_url = DATABASE_URL
    if "sslmode=" not in db_url:
        separator = "&" if "?" in db_url else "?"
        db_url = f"{db_url}{separator}sslmode=require"

    return db_url
