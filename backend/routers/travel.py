import logging
import traceback
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from backend.schemas.common import ErrorResponse
from backend.schemas.travel import (
    ApprovalRequest,
    TravelRequest,
    TravelResponse,
    TravelThreadStateResponse,
)
from backend.services.auth_service import get_current_user
from backend.services.graph import (
    get_thread_state,
    resume_travel_agent,
    run_travel_agent,
)
from backend.services.rate_limiter import api_rate_limiter

logger = logging.getLogger("Travel Agent.routers.travel")

router = APIRouter(
    prefix="/api/travel",
    tags=["Travel Planner"],
    dependencies=[Depends(get_current_user), Depends(api_rate_limiter)],
)


@router.post(
    "",
    response_model=TravelResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate Travel Plan Draft",
    description=(
        "Initiates the LangGraph multi-agent workflow. The supervisor agent "
        "validates input with guardrails, routes tasks dynamically to specialist "
        "agents (flights, hotels, weather, budget), and drafts an itinerary. "
        "Execution pauses at the Human-in-the-Loop review step awaiting approval."
    ),
    responses={
        200: {
            "description": "Travel plan generated or draft waiting for review",
            "model": TravelResponse,
        },
        400: {"description": "Invalid input message", "model": ErrorResponse},
        500: {"description": "Internal server or agent error", "model": ErrorResponse},
    },
)
async def create_travel_plan(request_data: TravelRequest):
    user_message = request_data.message.strip()
    if not user_message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty.",
        )

    try:
        result = run_travel_agent(
            user_input=user_message,
            thread_id=request_data.thread_id,
        )
        return result
    except Exception as exc:
        logger.error("Error executing travel agent: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.post(
    "/approve",
    response_model=TravelResponse,
    status_code=status.HTTP_200_OK,
    summary="Approve or Revise Travel Plan (Human-in-the-Loop)",
    description=(
        "Resumes a paused LangGraph thread. If approved is true, the final agent "
        "polishes the draft into a comprehensive itinerary. If approved is false, "
        "feedback is incorporated to revise the travel plan."
    ),
    responses={
        200: {
            "description": "Workflow resumed and updated travel plan produced",
            "model": TravelResponse,
        },
        400: {
            "description": "Missing thread ID or missing revision feedback",
            "model": ErrorResponse,
        },
        500: {"description": "Internal workflow error", "model": ErrorResponse},
    },
)
async def approve_travel_plan(request_data: ApprovalRequest):
    if not request_data.approved and not request_data.feedback.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide revision feedback when rejecting the draft.",
        )

    try:
        result = resume_travel_agent(
            thread_id=request_data.thread_id,
            approved=request_data.approved,
            feedback=request_data.feedback,
        )
        return result
    except Exception as exc:
        logger.error("Error resuming travel agent: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.get(
    "/state/{thread_id}",
    response_model=TravelThreadStateResponse,
    status_code=status.HTTP_200_OK,
    summary="Inspect Thread Checkpoint State",
    description="Retrieves the current state and execution status of a conversation thread from the LangGraph checkpointer.",
    responses={
        200: {"description": "Thread state retrieved successfully", "model": TravelThreadStateResponse},
        500: {"description": "Error retrieving state", "model": ErrorResponse},
    },
)
async def get_travel_thread_state(thread_id: str):
    try:
        return get_thread_state(thread_id=thread_id)
    except Exception as exc:
        logger.error("Error fetching thread state: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )
