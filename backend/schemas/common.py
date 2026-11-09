from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field(default="ok", description="Overall service status", examples=["ok"])
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="Current server time (UTC)",
    )
    message: str = Field(
        default="Travel Agent AI API is running",
        description="Health status message",
        examples=["Travel Agent AI API is running"],
    )
    features: list[str] = Field(
        default_factory=lambda: [
            "supervisor_agent",
            "input_guardrail",
            "flight_agent",
            "hotel_agent",
            "weather_agent",
            "budget_agent",
            "itinerary_agent",
            "human_in_the_loop",
            "mcp_tools",
        ],
        description="Enabled system capabilities",
    )
    environment: dict[str, Any] = Field(
        default_factory=dict,
        description="Status of configured environment keys and connections",
    )


class ErrorResponse(BaseModel):
    """Standardized error response schema."""
    success: bool = Field(default=False, description="Operation success flag")
    error: str = Field(..., description="Error message explanation")
    details: Any = Field(default=None, description="Optional diagnostic details or stack trace excerpt")


class SystemInfoResponse(BaseModel):
    """System information and architecture details."""
    app_name: str = Field(default="Travel Agent AI", description="Application name")
    version: str = Field(default="2.0.0", description="API version")
    description: str = Field(..., description="Application description")
    architecture: str = Field(
        default="LangGraph Multi-Agent StateGraph with Supervisor Routing & HITL Interrupts",
        description="Underlying orchestration architecture",
    )
    available_agents: list[str] = Field(
        default_factory=lambda: [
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
        description="Available agents in the LangGraph workflow",
    )
    mcp_servers: list[str] = Field(
        default_factory=lambda: ["tavily", "aviationstack", "weather"],
        description="Registered MCP server endpoints",
    )
    observability: str = Field(
        default="LangSmith End-to-End LLM Tracing & Observability",
        description="Active observability framework",
    )
