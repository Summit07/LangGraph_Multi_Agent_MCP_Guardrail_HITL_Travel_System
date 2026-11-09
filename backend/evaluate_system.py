#!/usr/bin/env python3
"""Ragas Multi-Agent Evaluation CLI Runner.

Evaluates the multi-agent travel system using Ragas quantitative metrics
(Faithfulness, Constraint Adherence, Itinerary Feasibility, Agent Goal Accuracy)
and connects directly with LangSmith traces.

Usage:
    # Run standard system benchmark
    python backend/evaluate_system.py --benchmark

    # Run benchmark on 1 case
    python backend/evaluate_system.py --benchmark --limit 1

    # List available evaluation metrics
    python backend/evaluate_system.py --list-metrics

    # Evaluate custom plan
    python backend/evaluate_system.py --query "3 days in Rome under $800" \
        --plan "Day 1: Colosseum ($20), Hostel ($50/night)..." \
        --context "Colosseum admission is 18 EUR. Roma Pass is 32 EUR."
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add project root and backend dir to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
for _p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.config import LANGSMITH_API_KEY, LANGSMITH_PROJECT, LANGSMITH_TRACING
from backend.schemas.evaluation import BenchmarkRunResponse, EvaluationResponse
from backend.services.ragas_service import (
    METRIC_DEFINITIONS,
    evaluate_single_plan,
    run_system_benchmark,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("ragas_cli")


def _format_score_bar(score: float, width: int = 20) -> str:
    """Renders an ASCII progress bar for numeric score 0.0 - 1.0."""
    filled = int(round(score * width))
    bar = "█" * filled + "░" * (width - filled)
    pct = f"{score * 100:5.1f}%"
    return f"[{bar}] {pct}"


def print_metrics_list():
    """Prints descriptions of all configured Ragas evaluation metrics."""
    print("\n" + "=" * 70)
    print("  RAGAS EVALUATION METRICS FOR MULTI-AGENT TRAVEL SYSTEM")
    print("=" * 70)
    for m in METRIC_DEFINITIONS:
        print(f"\n  • Metric:      {m.name}")
        print(f"    Category:    {m.category}")
        print(f"    Target:      {m.target_threshold:.0%}")
        print(f"    Description: {m.description}")
    print("\n" + "=" * 70 + "\n")


def print_benchmark_results(result: BenchmarkRunResponse):
    """Pretty prints benchmark evaluation results."""
    print("\n" + "=" * 78)
    print("          RAGAS SYSTEM BENCHMARK EVALUATION REPORT")
    print("=" * 78)
    print(f"  Benchmark Cases Evaluated: {result.total_cases}")
    print(f"  Overall System Score:      {result.overall_benchmark_score:.2%}")
    passed_cases = len([c for c in result.case_results if c.passed])
    status_label = "PASSED" if result.overall_benchmark_score >= 0.70 else "NEEDS_REVIEW"
    print(f"  System Status:             {status_label} ({passed_cases}/{result.total_cases} cases passed)")

    print("\n" + "-" * 78)
    print("  LANGSMITH OBSERVABILITY TRACE")
    print("-" * 78)
    print(f"  LangSmith Project:   {result.langsmith_project or LANGSMITH_PROJECT}")
    print(f"  Tracing Active:      {LANGSMITH_TRACING and bool(LANGSMITH_API_KEY)}")
    if result.langsmith_trace_url:
        print(f"  LangSmith Trace URL: {result.langsmith_trace_url}")

    print("\n" + "-" * 78)
    print("  SYSTEM-WIDE AVERAGE METRICS")
    print("-" * 78)
    for name, score in sorted(result.average_scores.items()):
        bar = _format_score_bar(score)
        print(f"  {name:26}: {bar} ({score:.3f})")

    print("\n" + "-" * 78)
    print("  INDIVIDUAL BENCHMARK CASES")
    print("-" * 78)
    for case in result.case_results:
        status_case = "PASS" if case.passed else "REVIEW"
        print(f"\n  [{status_case}] Case {case.case_id}: {case.title} (Score: {case.overall_score:.2%})")
        print(f"  Query: \"{case.query}\"")
        for m_name, m_score in case.metrics.items():
            bar = _format_score_bar(m_score)
            print(f"    - {m_name:24}: {bar} ({m_score:.3f})")

    print("\n" + "=" * 78)
    if result.summary:
        print(f"  Summary: {result.summary}")
    print("=" * 78 + "\n")


def print_single_evaluation(result: EvaluationResponse):
    """Pretty prints a single query/plan evaluation result."""
    print("\n" + "=" * 78)
    print("          RAGAS SINGLE PLAN EVALUATION REPORT")
    print("=" * 78)
    print(f"  User Query:       {result.query}")
    print(f"  Composite Score:  {result.overall_score:.2%}")
    status_str = "PASSED" if result.overall_score >= 0.70 else "NEEDS_REVIEW"
    print(f"  Status:           {status_str}")

    print("\n" + "-" * 78)
    print("  LANGSMITH OBSERVABILITY TRACE")
    print("-" * 78)
    print(f"  LangSmith Project:   {LANGSMITH_PROJECT}")
    if result.langsmith_run_id:
        print(f"  LangSmith Run ID:    {result.langsmith_run_id}")
    if result.langsmith_trace_url:
        print(f"  LangSmith Trace URL: {result.langsmith_trace_url}")

    print("\n" + "-" * 78)
    print("  EVALUATION METRIC BREAKDOWN")
    print("-" * 78)
    for m in result.metrics:
        bar = _format_score_bar(m.score)
        print(f"  {m.name:26}: {bar} ({m.score:.3f})")
        if m.reason:
            print(f"    Reasoning: {m.reason}")

    print("\n" + "=" * 78 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Ragas Quantitative Evaluation CLI for LangGraph Multi-Agent Travel System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run full multi-agent benchmark suite",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of benchmark cases to evaluate (default: all)",
    )
    parser.add_argument(
        "--list-metrics",
        action="store_true",
        help="Show all configured Ragas evaluation metrics and definitions",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="User query to evaluate",
    )
    parser.add_argument(
        "--plan",
        type=str,
        default=None,
        help="Generated travel itinerary/plan to evaluate against query",
    )
    parser.add_argument(
        "--context",
        action="append",
        dest="contexts",
        help="MCP tool context snippet (can be specified multiple times)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON instead of formatted text",
    )

    args = parser.parse_args()

    if args.list_metrics:
        print_metrics_list()
        return

    if args.benchmark:
        logger.info("Executing Ragas benchmark suite (limit=%s)...", args.limit)
        result = run_system_benchmark(limit=args.limit)
        if args.json:
            print(result.model_dump_json(indent=2))
        else:
            print_benchmark_results(result)
        sys.exit(0 if result.overall_benchmark_score >= 0.70 else 1)

    if args.query and args.plan:
        contexts = args.contexts or [
            "AviationStack flight verified. Weather confirmed sunny 22C. Tavily verified accommodations."
        ]
        logger.info("Evaluating single travel plan for query: %s", args.query)
        result = evaluate_single_plan(
            query=args.query,
            response=args.plan,
            contexts=contexts,
        )
        if args.json:
            print(result.model_dump_json(indent=2))
        else:
            print_single_evaluation(result)
        sys.exit(0 if result.overall_score >= 0.70 else 1)

    # If no arguments provided, display help and suggest running benchmark
    parser.print_help()
    print("\nTip: Run 'python backend/evaluate_system.py --benchmark --limit 1' for a quick test run.")


if __name__ == "__main__":
    main()
