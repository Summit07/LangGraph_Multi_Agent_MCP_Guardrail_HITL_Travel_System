from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class EvaluationRequest(BaseModel):
    """Payload to evaluate a travel response with Ragas."""
    query: str | None = Field(
        default=None,
        description="The user's travel planning prompt",
        examples=["Plan a 5-day cultural trip to Kyoto and Osaka from Singapore on a $2,000 budget."],
    )
    response: str | None = Field(
        default=None,
        description="The generated itinerary / plan response to evaluate",
    )
    contexts: list[str] | None = Field(
        default=None,
        description="List of retrieved contexts from specialist agents (flights, hotels, weather, budget)",
    )
    thread_id: str | None = Field(
        default=None,
        description="Optional LangGraph thread ID. If provided, state values are automatically fetched from the checkpointer.",
        examples=["user_a1b2c3d4e5f6"],
    )


class BenchmarkRequest(BaseModel):
    """Payload to trigger benchmark run."""
    limit: int | None = Field(
        default=None,
        description="Limit the number of benchmark scenarios evaluated (default: all)",
    )


class MetricScore(BaseModel):
    """Individual Ragas metric score."""
    name: str = Field(..., description="Metric identifier (e.g., faithfulness, constraint_adherence)")
    score: float = Field(..., ge=0.0, le=1.0, description="Normalized score between 0.0 and 1.0")
    passed: bool = Field(..., description="Whether score meets the acceptance threshold (typically >= 0.70)")
    description: str = Field(..., description="Metric definition and evaluation objective")
    reason: str | None = Field(default=None, description="Diagnostic commentary or evaluator justification")


EvaluationMetricScore = MetricScore


class EvaluationResponse(BaseModel):
    """Response containing quantitative evaluation scores computed by Ragas."""
    success: bool = Field(default=True, description="Evaluation run status flag")
    query: str = Field(..., description="Evaluated user request")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Overall composite quality score (0.0 - 1.0)")
    metrics: list[MetricScore] = Field(default_factory=list, description="Detailed per-metric evaluation scores")
    faithfulness_score: float | None = Field(default=None, description="Faithfulness to retrieved MCP context (0.0 - 1.0)")
    constraint_adherence_score: float | None = Field(default=None, description="Adherence to trip constraints (0.0 - 1.0)")
    itinerary_feasibility_score: float | None = Field(default=None, description="Day-by-day practical sequencing feasibility (0.0 - 1.0)")
    agent_goal_accuracy_score: float | None = Field(default=None, description="Agent goal fulfillment accuracy (0.0 - 1.0)")
    langsmith_run_id: str | None = Field(default=None, description="LangSmith Run ID tracking evaluator execution")
    langsmith_trace_url: str | None = Field(default=None, description="Direct URL to inspect evaluator traces in LangSmith")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 evaluation timestamp",
    )
    details: dict[str, Any] = Field(default_factory=dict, description="Raw evaluator outputs and token breakdown")


class BenchmarkCaseResult(BaseModel):
    """Results for an individual test case within the benchmark suite."""
    case_id: str = Field(..., description="Benchmark scenario identifier")
    title: str = Field(..., description="Human-readable scenario title")
    query: str = Field(..., description="User query under test")
    overall_score: float = Field(..., description="Composite case score (0.0 - 1.0)")
    metrics: dict[str, float] = Field(default_factory=dict, description="Metric name to score mapping")
    passed: bool = Field(..., description="Whether case meets passing criteria")


class BenchmarkRunResponse(BaseModel):
    """Aggregated benchmark evaluation across diverse travel planning personas."""
    success: bool = Field(default=True, description="Benchmark run status flag")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 evaluation timestamp",
    )
    total_cases: int = Field(..., description="Number of benchmark test cases evaluated")
    overall_benchmark_score: float = Field(..., description="Aggregate system score (0.0 - 1.0)")
    average_scores: dict[str, float] = Field(default_factory=dict, description="Average score per metric")
    case_results: list[BenchmarkCaseResult] = Field(default_factory=list, description="Per-case evaluations")
    langsmith_project: str = Field(default="tripmate-travel-system", description="LangSmith project where traces were logged")
    langsmith_trace_url: str | None = Field(default=None, description="Direct URL to inspect benchmark runs in LangSmith")
    summary: str = Field(..., description="High-level evaluation assessment summary")


class MetricMetadata(BaseModel):
    """Specification of an evaluator metric."""
    name: str = Field(..., description="Metric key")
    category: str = Field(..., description="RAG / Agent category")
    description: str = Field(..., description="Explanation of what this metric evaluates")
    target_threshold: float = Field(default=0.70, description="Recommended passing threshold")
