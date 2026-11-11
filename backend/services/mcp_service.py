import os
import shutil
import sys
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient
from langsmith import traceable

from backend.config import (
    AVIATION_STACK_API_KEY,
    OPENWEATHER_API_KEY,
    TAVILY_API_KEY,
    WEATHER_SERVER_PATH,
)
from backend.services.llm_service import build_groq_llm, invoke_groq_messages

UVX_COMMAND = shutil.which("uvx") or "uvx"


def _subprocess_env(**updates: str | None) -> dict[str, str]:
    """Copy current environment and overlay key updates."""
    env = os.environ.copy()
    for key, value in updates.items():
        if value:
            env[key] = value
    return env


def _build_mcp_client() -> MultiServerMCPClient:
    """Build the MultiServerMCPClient mapping with current configuration."""
    server_configs: dict[str, Any] = {
        "tavily": {
            "transport": "streamable_http",
            "url": (
                "https://mcp.tavily.com/mcp/"
                f"?tavilyApiKey={TAVILY_API_KEY or ''}"
            ),
        },
        "aviationstack": {
            "transport": "stdio",
            "command": UVX_COMMAND,
            "args": ["aviationstack-mcp"],
            "env": _subprocess_env(
                AVIATION_STACK_API_KEY=AVIATION_STACK_API_KEY,
            ),
        },
        "weather": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(WEATHER_SERVER_PATH)],
            "env": _subprocess_env(
                OPENWEATHER_API_KEY=OPENWEATHER_API_KEY,
            ),
        },
    }
    return MultiServerMCPClient(server_configs)


# Global MCP client instance
mcp_client = _build_mcp_client()


def get_llm(model: str | None = None, max_tokens: int | None = None) -> ChatGroq:
    """Return a configured ChatGroq instance."""
    return build_groq_llm(model=model, max_tokens=max_tokens)


async def get_server_tool(server_name: str, tool_name: str):
    """Safely fetch a specific tool from an MCP server."""
    if server_name == "tavily" and not TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY is missing in environment.")

    if server_name == "aviationstack":
        if not AVIATION_STACK_API_KEY:
            raise RuntimeError("AVIATION_STACK_API_KEY is missing in environment.")
        if shutil.which("uvx") is None:
            raise RuntimeError("uvx was not found. Please install uv (astral.sh/uv).")

    if server_name == "weather":
        if not OPENWEATHER_API_KEY:
            raise RuntimeError("OPENWEATHER_API_KEY is missing in environment.")
        if not Path(WEATHER_SERVER_PATH).is_file():
            raise FileNotFoundError(f"Weather MCP server not found at: {WEATHER_SERVER_PATH}")

    tools = await mcp_client.get_tools(server_name=server_name)
    tool = next((item for item in tools if item.name == tool_name), None)

    if tool is None:
        available_tools = ", ".join(sorted(item.name for item in tools)) or "none"
        raise RuntimeError(
            f"MCP tool '{tool_name}' not found on server '{server_name}'. "
            f"Available tools: {available_tools}"
        )

    return tool


@traceable(name="Tavily Accommodation Search (MCP)", run_type="tool", tags=["mcp", "tavily", "hotels"])
async def tavily_mcp_search(query: str) -> Any:
    """Search Tavily for accommodations and travel information."""
    tool = await get_server_tool("tavily", "tavily_search")
    return await tool.ainvoke({"query": query})


@traceable(name="AviationStack Query (MCP)", run_type="tool", tags=["mcp", "aviationstack", "flights"])
async def aviation_mcp_call(tool_name: str, tool_args: dict[str, Any] | None = None) -> Any:
    """Call an AviationStack tool."""
    tool = await get_server_tool("aviationstack", tool_name)
    return await tool.ainvoke(tool_args or {})


@traceable(name="OpenWeather Current Weather (MCP)", run_type="tool", tags=["mcp", "weather", "openweather"])
async def weather_mcp_search(city: str) -> Any:
    """Query current weather for a city using OpenWeather MCP."""
    tool = await get_server_tool("weather", "get_current_weather")
    return await tool.ainvoke({"city": city})


@traceable(name="OpenWeather 5-Day Forecast (MCP)", run_type="tool", tags=["mcp", "weather", "forecast"])
async def forecast_mcp_search(city: str) -> Any:
    """Query 5-day weather forecast for a city using OpenWeather MCP."""
    tool = await get_server_tool("weather", "get_forecast")
    return await tool.ainvoke({"city": city})


@traceable(name="Extract Destination (LLM)", run_type="llm", tags=["llm", "nlp", "destination"])
def extract_destination(query: str, llm_instance: ChatGroq | None = None) -> str:
    """Extract destination city/country from user travel query."""
    prompt = f"""
Extract only the destination city or country from the travel request.

Travel request:
{query}

Return only the destination name.
Do not add any explanation.
"""
    if llm_instance is not None:
        response = llm_instance.invoke(prompt)
    else:
        response = invoke_groq_messages(
            [HumanMessage(content=prompt)],
            max_tokens=100,
            run_name="Extract Destination (LLM)",
        )
    destination = str(response.content).strip()
    if not destination:
        raise ValueError("The destination could not be extracted.")
    return destination


async def check_all_mcp_servers() -> list[dict[str, Any]]:
    """Test every MCP server independently and report statuses."""
    results = []
    for server_name in ("tavily", "aviationstack", "weather"):
        try:
            tools = await mcp_client.get_tools(server_name=server_name)
            tool_names = [tool.name for tool in tools]
            results.append({
                "name": server_name,
                "status": "OK",
                "tools": tool_names,
                "error": None,
            })
        except Exception as exc:
            results.append({
                "name": server_name,
                "status": "FAILED",
                "tools": [],
                "error": f"{type(exc).__name__}: {str(exc)}",
            })
    return results
