from backend.routers.auth import router as auth_router
from backend.routers.evaluation import router as evaluation_router
from backend.routers.health import router as health_router
from backend.routers.tools import router as tools_router
from backend.routers.travel import router as travel_router

__all__ = ["auth_router", "travel_router", "tools_router", "health_router", "evaluation_router"]
