import logging
import traceback
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from backend.schemas.common import ErrorResponse
from backend.schemas.evaluation import (
    BenchmarkRequest,
    BenchmarkRunResponse,
    EvaluationRequest,
    EvaluationResponse,
    MetricMetadata,
)
from backend.services.auth_service import get_current_user
from backend.services.ragas_service import (
    METRIC_DEFINITIONS,
    evaluate_single_plan,
    evaluate_thread_state,
    run_system_benchmark,
)
from backend.services.rate_limiter import api_rate_limiter

logger = logging.getLogger("tripmate.routers.evaluation")

router = APIRouter(
    prefix="/api/evaluate",
    tags=["Ragas Evaluation"],
    dependencies=[Depends(get_current_user), Depends(api_rate_limiter)],
)


@router.post(
    "",
    response_model=EvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Travel Plan with Ragas",
    description=(
        "Performs quantitative evaluation of a travel itinerary using Ragas. "
        "Measures Faithfulness to retrieved MCP context (flights, hotels, weather, budget), "
        "User Constraint Adherence, Itinerary Feasibility, and Agent Goal Accuracy. "
        "Evaluator execution traces are logged automatically to LangSmith."
    ),
    responses={
        200: {"description": "Ragas evaluation completed successfully", "model": EvaluationResponse},
        400: {"description": "Invalid input arguments", "model": ErrorResponse},
        500: {"description": "Evaluation engine error", "model": ErrorResponse},
    },
)
async def evaluate_plan_endpoint(request_data: EvaluationRequest):
    try:
        # Option 1: Evaluate a persisted thread state from checkpointer
        if request_data.thread_id:
            return evaluate_thread_state(request_data.thread_id.strip())

        # Option 2: Evaluate explicitly provided query and response
        query = (request_data.query or "").strip()
        response = (request_data.response or "").strip()
        contexts = request_data.contexts or []

        if not query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either 'thread_id' or 'query' must be provided for evaluation.",
            )

        if not response:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Generated response / itinerary text must be provided when not evaluating via 'thread_id'.",
            )

        return evaluate_single_plan(
            query=query,
            response=response,
            contexts=contexts,
        )
    except HTTPException:
        raise
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err),
        )
    except Exception as exc:
        logger.error("Ragas evaluation endpoint error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.post(
    "/benchmark",
    response_model=BenchmarkRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Full System Benchmark Suite",
    description=(
        "Executes Ragas evaluation across a multi-scenario travel benchmark suite "
        "(family cultural trip, luxury romantic holiday, budget weekend getaway). "
        "Logs telemetry to LangSmith and returns aggregate scores and per-scenario breakdowns."
    ),
    responses={
        200: {"description": "Benchmark run finished successfully", "model": BenchmarkRunResponse},
        500: {"description": "Benchmark run error", "model": ErrorResponse},
    },
)
async def run_benchmark_endpoint(benchmark_req: BenchmarkRequest | None = None):
    try:
        limit = benchmark_req.limit if benchmark_req else None
        return run_system_benchmark(limit=limit)
    except Exception as exc:
        logger.error("Ragas benchmark execution error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": str(exc),
                "details": traceback.format_exc(),
            },
        )


@router.get(
    "/metrics",
    response_model=list[MetricMetadata],
    status_code=status.HTTP_200_OK,
    summary="List Ragas Evaluation Metrics",
    description="Returns metadata, definitions, categories, and target passing thresholds for all active Ragas evaluators.",
)
async def list_evaluation_metrics():
    return METRIC_DEFINITIONS
