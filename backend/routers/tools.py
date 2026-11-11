import logging
import traceback
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from backend.schemas.common import ErrorResponse
from backend.schemas.tools import (
    DestinationRequest,
    DestinationResponse,
    FlightToolRequest,
    FlightToolResponse,
    HotelSearchRequest,
    HotelSearchResponse,
    ToolsStatusResponse,
    WeatherRequest,
    WeatherResponse,
)
from backend.services.auth_service import get_current_user
from backend.services.mcp_service import (
    aviation_mcp_call,
    check_all_mcp_servers,
    extract_destination,
    forecast_mcp_search,
    tavily_mcp_search,
    weather_mcp_search,
)
from backend.services.rate_limiter import api_rate_limiter

logger = logging.getLogger("Travel Agent.routers.tools")

router = APIRouter(
    prefix="/api/tools",
    tags=["MCP & Specialist Tools"],
    dependencies=[Depends(get_current_user), Depends(api_rate_limiter)],
)


@router.post(
    "/weather",
    response_model=WeatherResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Weather & Forecast",
    description="Queries current weather and 5-day forecast for a city via the OpenWeather MCP tool.",
    responses={
        200: {"description": "Weather data retrieved successfully", "model": WeatherResponse},
        400: {"description": "Invalid city argument", "model": ErrorResponse},
        500: {"description": "Weather MCP server error", "model": ErrorResponse},
    },
)
async def get_weather_info(request_data: WeatherRequest):
    city = request_data.city.strip()
    if not city:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="City name cannot be empty.",
        )

    try:
        current_weather = await weather_mcp_search(city)
        forecast = None
        try:
            forecast = await forecast_mcp_search(city)
        except Exception as forecast_exc:
            logger.warning("Forecast lookup failed: %s", forecast_exc)

        return {
            "success": True,
            "city": city,
            "current_weather": current_weather,
            "forecast": forecast,
        }
    except Exception as exc:
        logger.error("Weather tool error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.post(
    "/destination",
    response_model=DestinationResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract Destination",
    description="Uses LLM prompting to extract the primary destination city or country from natural language text.",
    responses={
        200: {"description": "Destination extracted successfully", "model": DestinationResponse},
        400: {"description": "Empty query", "model": ErrorResponse},
        500: {"description": "Extraction error", "model": ErrorResponse},
    },
)
async def extract_destination_tool(request_data: DestinationRequest):
    query = request_data.query.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty.",
        )

    try:
        destination = extract_destination(query)
        return {"success": True, "destination": destination}
    except Exception as exc:
        logger.error("Destination extraction error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.post(
    "/hotels",
    response_model=HotelSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Search Hotels via Tavily MCP",
    description="Performs an online search for accommodations and hotels using the Tavily MCP adapter.",
    responses={
        200: {"description": "Search results retrieved successfully", "model": HotelSearchResponse},
        400: {"description": "Empty query", "model": ErrorResponse},
        500: {"description": "Tavily MCP error", "model": ErrorResponse},
    },
)
async def search_hotels_tool(request_data: HotelSearchRequest):
    query = request_data.query.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty.",
        )

    try:
        results = await tavily_mcp_search(query)
        return {"success": True, "query": query, "results": results}
    except Exception as exc:
        logger.error("Tavily search error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.post(
    "/flights",
    response_model=FlightToolResponse,
    status_code=status.HTTP_200_OK,
    summary="Query AviationStack MCP",
    description="Invokes AviationStack MCP tools (e.g. list_airports, list_airlines, flights).",
    responses={
        200: {"description": "Aviation data retrieved", "model": FlightToolResponse},
        400: {"description": "Invalid tool name", "model": ErrorResponse},
        500: {"description": "AviationStack error", "model": ErrorResponse},
    },
)
async def query_flights_tool(request_data: FlightToolRequest):
    tool_name = request_data.tool_name.strip()
    if not tool_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="tool_name cannot be empty.",
        )

    try:
        results = await aviation_mcp_call(tool_name, request_data.tool_args)
        return {"success": True, "tool_name": tool_name, "results": results}
    except Exception as exc:
        logger.error("AviationStack error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.get(
    "/status",
    response_model=ToolsStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Check MCP Servers Status",
    description="Probes the connectivity and available tools for each configured MCP server (Tavily, AviationStack, OpenWeather).",
)
async def mcp_servers_status():
    servers = await check_all_mcp_servers()
    return {"success": True, "servers": servers}
