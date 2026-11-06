from typing import Any
from pydantic import BaseModel, Field


class WeatherRequest(BaseModel):
    """Request for weather information."""
    city: str = Field(..., min_length=1, description="City name to fetch weather for", examples=["Tokyo"])


class WeatherResponse(BaseModel):
    """Weather information response."""
    success: bool = Field(default=True, description="Success status")
    city: str = Field(..., description="Destination city name")
    current_weather: Any = Field(..., description="Current weather data from OpenWeather MCP")
    forecast: Any = Field(default=None, description="Forecast data from OpenWeather MCP")


class DestinationRequest(BaseModel):
    """Request to extract destination from free text."""
    query: str = Field(
        ...,
        min_length=1,
        description="Travel request prompt",
        examples=["I want to visit Tokyo and Kyoto for 10 days in April"],
    )


class DestinationResponse(BaseModel):
    """Extracted destination response."""
    success: bool = Field(default=True, description="Success status")
    destination: str = Field(..., description="Extracted city or country name", examples=["Tokyo"])


class HotelSearchRequest(BaseModel):
    """Request to search hotels using Tavily MCP."""
    query: str = Field(
        ...,
        min_length=1,
        description="Search query for hotels and accommodations",
        examples=["Best boutique hotels in Shinjuku Tokyo under $150 per night"],
    )


class HotelSearchResponse(BaseModel):
    """Hotel search results from Tavily MCP."""
    success: bool = Field(default=True, description="Success status")
    query: str = Field(..., description="Original query")
    results: Any = Field(..., description="Search results from Tavily MCP")


class FlightToolRequest(BaseModel):
    """Request to invoke an AviationStack MCP tool."""
    tool_name: str = Field(
        ...,
        min_length=1,
        description="AviationStack tool name (e.g. list_airports, list_airlines, flights)",
        examples=["list_airports"],
    )
    tool_args: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional tool arguments",
        examples=[{"search": "HND"}],
    )


class FlightToolResponse(BaseModel):
    """Response from AviationStack MCP tool."""
    success: bool = Field(default=True, description="Success status")
    tool_name: str = Field(..., description="Invoked tool name")
    results: Any = Field(..., description="Tool output")


class MCPStatusItem(BaseModel):
    """Status entry for an individual MCP server."""
    name: str = Field(..., description="MCP server name", examples=["tavily"])
    status: str = Field(..., description="Server status (OK or FAILED)", examples=["OK"])
    tools: list[str] = Field(default_factory=list, description="Available tool names on this server")
    error: str | None = Field(default=None, description="Error message if the server failed")


class ToolsStatusResponse(BaseModel):
    """Overall MCP servers connection status."""
    success: bool = Field(default=True, description="Success status")
    servers: list[MCPStatusItem] = Field(..., description="List of MCP servers and their statuses")
