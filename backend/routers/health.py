from datetime import datetime, timezone
from fastapi import APIRouter, Depends, status

from backend.config import (
    AVIATION_STACK_API_KEY,
    DATABASE_URL,
    GROQ_API_KEY,
    LANGSMITH_API_KEY,
    LANGSMITH_PROJECT,
    LANGSMITH_TRACING,
    OPENWEATHER_API_KEY,
    TAVILY_API_KEY,
)
from backend.schemas.common import HealthResponse, SystemInfoResponse
from backend.services.rate_limiter import api_rate_limiter

router = APIRouter(
    tags=["System & Health"],
    dependencies=[Depends(api_rate_limiter)],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Returns current service status, active features, timestamp, and configured environment capabilities.",
)
async def health_check():
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
        message="Travel_Agent AI API is running",
        features=[
            "supervisor_agent",
            "input_guardrail",
            "flight_agent",
            "hotel_agent",
            "weather_agent",
            "budget_agent",
            "itinerary_agent",
            "human_in_the_loop",
            "mcp_tools",
            "langsmith_observability",
            "jwt_authentication",
            "router_rate_limiting",
            "fastapi_swagger",
        ],
        environment={
            "groq_configured": bool(GROQ_API_KEY),
            "database_configured": bool(DATABASE_URL),
            "tavily_configured": bool(TAVILY_API_KEY),
            "aviationstack_configured": bool(AVIATION_STACK_API_KEY),
            "openweather_configured": bool(OPENWEATHER_API_KEY),
            "langsmith_configured": bool(LANGSMITH_API_KEY),
            "langsmith_tracing": LANGSMITH_TRACING,
            "langsmith_project": LANGSMITH_PROJECT,
        },
    )


@router.get(
    "/api/info",
    response_model=SystemInfoResponse,
    status_code=status.HTTP_200_OK,
    summary="System Information",
    description="Provides architecture overview, registered LangGraph agents, and MCP integrations.",
)
async def system_info():
    return SystemInfoResponse(
        app_name="Travel_Agent AI",
        version="2.0.0",
        description=(
            "LangGraph Multi-Agent Travel Planner with Supervisor, "
            "Input Guardrails, Human-in-the-Loop, Model Context Protocol (MCP), and LangSmith Observability."
        ),
        architecture="LangGraph Multi-Agent StateGraph with Supervisor Routing, HITL Interrupts & LangSmith Tracing",
        available_agents=[
            "supervisor",
            "guardrail_blocked",
            "flight_agent",
            "hotel_agent",
            "weather_agent",
            "budget_agent",
            "itinerary_agent",
            "human_approval",
            "final_agent",
        ],
        mcp_servers=["tavily", "aviationstack", "weather"],
        observability="LangSmith End-to-End LLM Tracing, Latency Monitoring & Token Tracking",
    )
