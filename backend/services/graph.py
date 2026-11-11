import asyncio
import json
import logging
import operator
import uuid
from typing import Annotated, Any, TypedDict

import psycopg
from psycopg.rows import dict_row
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langchain_core.tracers.context import collect_runs
from langsmith import traceable

from backend.config import (
    LANGSMITH_API_KEY,
    LANGSMITH_TRACING,
    get_formatted_database_url,
    get_langsmith_run_url,
)
from backend.services.llm_service import (
    build_groq_llm,
    extract_mcp_text,
    format_tavily_hotels,
    invoke_groq_messages,
    truncate_text,
)
from backend.services.mcp_service import (
    aviation_mcp_call,
    extract_destination,
    forecast_mcp_search,
    tavily_mcp_search,
    weather_mcp_search,
)

logger = logging.getLogger("Travel_Agent.graph")

# =========================
# LLM helper
# =========================
def _get_llm(model: str | None = None, max_tokens: int | None = None) -> ChatGroq:
    return build_groq_llm(model=model, max_tokens=max_tokens)


# =========================
# State Definition
# =========================
class TravelState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str

    # Supervisor + guardrail state
    guardrail_allowed: bool
    guardrail_reason: str
    selected_agents: list[str]
    trip_constraints: dict[str, Any]
    supervisor_reasoning: str

    # Specialist results
    flight_results: str
    hotel_results: str
    weather_results: str
    itinerary: str

    # Budget + HITL state
    budget_results: str
    approval_request: str
    approved: bool
    human_feedback: str
    final_response: str

    llm_calls: int


# =========================
# Shared Helpers
# =========================
KNOWN_AGENTS = {
    "flight_agent",
    "hotel_agent",
    "weather_agent",
    "budget_agent",
    "itinerary_agent",
}

AGENT_ORDER = [
    "flight_agent",
    "hotel_agent",
    "weather_agent",
    "budget_agent",
    "itinerary_agent",
]


@traceable(name="LLM Text Generation", run_type="llm")
def _llm_text(system_prompt: str, user_prompt: str, run_name: str | None = None) -> str:
    response = invoke_groq_messages(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ],
        max_tokens=450,
        run_name=run_name,
    )
    return str(response.content)


def _json_from_llm(text: str) -> dict[str, Any]:
    """Extract the first complete JSON object returned by the model."""
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("The model did not return a JSON object.")

    return json.loads(text[start : end + 1])


def _empty_constraints() -> dict[str, Any]:
    return {
        "destination": "",
        "origin": "",
        "duration": "",
        "budget": "",
        "travel_style": "",
        "special_preferences": [],
    }


# =========================
# Supervisor Agent + Input Guardrail
# =========================
@traceable(name="Supervisor Agent (Guardrails & Dynamic Routing)", run_type="chain", tags=["supervisor", "guardrail"])
def supervisor_agent(state: TravelState):
    query = state["user_query"]
    llm_calls = state.get("llm_calls", 0)

    guardrail_prompt = f"""
Determine whether the following request belongs to travel planning or travel
information. Valid requests can include destinations, flights, hotels, weather,
budgets, visas, transportation, sightseeing, food, packing, or itineraries.

Block clearly unrelated requests and requests asking for harmful or illegal
instructions. Do not block a valid travel request merely because some details
are missing.

Return strict JSON only:
{{
  "allowed": true,
  "reason": ""
}}

User request:
{query}
"""

    try:
        guardrail_raw = _llm_text(
            "You are the input guardrail for a travel-planning application. "
            "Return strict JSON only.",
            guardrail_prompt,
            run_name="Input Guardrail Validation",
        )
        guardrail_result = _json_from_llm(guardrail_raw)
        allowed = bool(guardrail_result.get("allowed", True))
        guardrail_reason = str(guardrail_result.get("reason", "")).strip()
        llm_calls += 1
    except Exception as exc:
        logger.warning("Guardrail fallback used: %s", exc)
        allowed = True
        guardrail_reason = "Guardrail validation fallback allowed the request."

    if not allowed:
        reason = guardrail_reason or (
            "Travel_Agent AI can only help with travel-planning requests. "
            "Please ask about a destination, flight, hotel, weather, budget, "
            "or itinerary."
        )
        return {
            "guardrail_allowed": False,
            "guardrail_reason": reason,
            "selected_agents": [],
            "trip_constraints": _empty_constraints(),
            "supervisor_reasoning": reason,
            "final_response": reason,
            "messages": [AIMessage(content=f"Guardrail blocked request: {reason}")],
            "llm_calls": llm_calls,
        }

    supervisor_prompt = f"""
You are the supervisor of a multi-agent travel-planning system.
Choose only the specialist agents needed for the request.

Available agents:
- flight_agent: flights, airports, airlines, routes, airfare, or booking advice
- hotel_agent: hotels, accommodation, neighborhoods, or places to stay
- weather_agent: weather, climate, season, forecast, or packing advice
- budget_agent: cost, affordability, price limits, or budget feasibility
- itinerary_agent: creates the integrated travel plan and must always be included

Return strict JSON only using this schema:
{{
  "selected_agents": ["flight_agent", "hotel_agent", "weather_agent", "budget_agent", "itinerary_agent"],
  "trip_constraints": {{
    "destination": "",
    "origin": "",
    "duration": "",
    "budget": "",
    "travel_style": "",
    "special_preferences": []
  }},
  "reasoning": ""
}}

User request:
{query}
"""

    try:
        supervisor_raw = _llm_text(
            "You route work to travel specialist agents. Return strict JSON only.",
            supervisor_prompt,
            run_name="Supervisor Dynamic Routing Classifier",
        )
        parsed = _json_from_llm(supervisor_raw)
        requested_agents = parsed.get("selected_agents", [])
        selected_agents = [
            name
            for name in AGENT_ORDER
            if name in requested_agents and name in KNOWN_AGENTS
        ]

        if "itinerary_agent" not in selected_agents:
            selected_agents.append("itinerary_agent")

        constraints = _empty_constraints()
        parsed_constraints = parsed.get("trip_constraints", {})
        if isinstance(parsed_constraints, dict):
            constraints.update(parsed_constraints)

        reasoning = str(parsed.get("reasoning", "")).strip()
        llm_calls += 1
    except Exception as exc:
        logger.warning("Supervisor fallback used: %s", exc)
        selected_agents = AGENT_ORDER.copy()
        constraints = _empty_constraints()
        reasoning = (
            "Supervisor parsing failed, so the original full travel workflow "
            "was selected as a safe fallback."
        )

    return {
        "guardrail_allowed": True,
        "guardrail_reason": guardrail_reason,
        "selected_agents": selected_agents,
        "trip_constraints": constraints,
        "supervisor_reasoning": reasoning,
        "messages": [AIMessage(content="Supervisor created the agent plan.")],
        "llm_calls": llm_calls,
    }


@traceable(name="Guardrail Blocked Node", run_type="chain", tags=["guardrail-blocked"])
def guardrail_blocked_agent(state: TravelState):
    reason = state.get("final_response") or state.get("guardrail_reason") or (
        "This request was blocked by the travel input guardrail."
    )
    return {
        "final_response": reason,
        "messages": [AIMessage(content=reason)],
    }


# =========================
# Specialist Agents
# =========================
FLIGHT_AGENT_PROMPT = """
You are a travel flight expert.

User Query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:
1. Likely departure airport
2. Likely arrival airport
3. Airlines serving this route
4. Typical flight duration
5. Estimated airfare range
6. Peak season pricing warning
7. Booking advice

Return concise travel guidance.
"""


@traceable(name="Flight Specialist Agent", run_type="chain", tags=["flight-agent", "specialist"])
def flight_agent(state: TravelState):
    query = state["user_query"]

    try:
        airports = asyncio.run(aviation_mcp_call("list_airports"))
        airlines = asyncio.run(aviation_mcp_call("list_airlines"))

        prompt = FLIGHT_AGENT_PROMPT.format(
            query=query,
            airport_data=truncate_text(extract_mcp_text(airports), 1200),
            airline_data=truncate_text(extract_mcp_text(airlines), 1200),
        )

        response = invoke_groq_messages(
            [
                SystemMessage(content="You are an expert travel flight planner."),
                HumanMessage(content=prompt),
            ],
            max_tokens=800,
            run_name="Flight Specialist Reasoning",
        )
        flight_data = response.content
    except Exception as exc:
        flight_data = f"Flight information unavailable: {exc}"

    return {
        "flight_results": flight_data,
        "messages": [AIMessage(content="Flight recommendations generated")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


@traceable(name="Hotel Specialist Agent", run_type="chain", tags=["hotel-agent", "specialist"])
def hotel_agent(state: TravelState):
    query = f"Best hotels for {state['user_query']}"

    try:
        raw_hotels = asyncio.run(tavily_mcp_search(query))
        hotel_results = format_tavily_hotels(raw_hotels, max_items=5, max_chars=2000)
        if not hotel_results:
            hotel_results = "No hotel search results returned; provide neighborhood guidance."
    except Exception as exc:
        logger.warning("Hotel MCP error: %s", exc)
        hotel_results = (
            "Live hotel search is temporarily unavailable. "
            "Provide general accommodation and neighborhood "
            "guidance based on the destination and clearly "
            "label it as non-live advice."
        )

    return {
        "hotel_results": hotel_results,
        "messages": [AIMessage(content="Hotel information processed.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


@traceable(name="Weather Specialist Agent", run_type="chain", tags=["weather-agent", "specialist"])
def weather_agent(state: TravelState):
    city = extract_destination(state["user_query"])

    try:
        weather_data = asyncio.run(weather_mcp_search(city))
        forecast_data = asyncio.run(forecast_mcp_search(city))

        weather_text = truncate_text(extract_mcp_text(weather_data), 800)
        forecast_text = truncate_text(extract_mcp_text(forecast_data), 1200)
        weather_results = f"Current Weather:\n{weather_text}\n\nForecast:\n{forecast_text}"
    except Exception as exc:
        logger.warning("Weather MCP error: %s", exc)
        weather_results = (
            f"Live weather information for {city} "
            "is temporarily unavailable. Give general "
            "seasonal guidance and advise the traveler "
            "to verify the forecast before departure."
        )

    return {
        "weather_results": weather_results,
        "messages": [AIMessage(content="Weather information processed.")],
    }


@traceable(name="Budget Analyst Agent", run_type="chain", tags=["budget-agent", "specialist"])
def budget_agent(state: TravelState):
    prompt = f"""
Analyze whether this trip is realistic for the user's budget.

User Query:
{state['user_query']}

Trip Constraints:
{state.get('trip_constraints', {})}

Flight Results:
{truncate_text(state.get('flight_results', ''), 1200)}

Hotel Results:
{truncate_text(state.get('hotel_results', ''), 1500)}

Weather Results:
{truncate_text(state.get('weather_results', ''), 1000)}

Return concise structured analysis:
1. Estimated cost categories
2. Budget risk areas
3. Money-saving suggestions
4. Overall feasibility

If exact live prices are unavailable, clearly label estimates as approximate.
"""
    response = invoke_groq_messages(
        [
            SystemMessage(content="You are a practical travel budget analyst."),
            HumanMessage(content=prompt),
        ],
        max_tokens=850,
        run_name="Budget Feasibility Analysis",
    )

    return {
        "budget_results": response.content,
        "messages": [AIMessage(content="Budget assessment generated.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


@traceable(name="Itinerary Specialist Agent", run_type="chain", tags=["itinerary-agent", "specialist"])
def itinerary_agent(state: TravelState):
    prompt = f"""
Create a complete travel itinerary.

User Query:
{state['user_query']}

Trip Constraints:
{state.get('trip_constraints', {})}

Flight Results:
{truncate_text(state.get('flight_results', ''), 1200)}

Hotel Results:
{truncate_text(state.get('hotel_results', ''), 1500)}

Weather Results:
{truncate_text(state.get('weather_results', ''), 900)}

Budget Results:
{truncate_text(state.get('budget_results', ''), 1200, preserve_tail=True)}

Make the itinerary practical, budget-aware, and easy to follow.
Create a clear draft that is ready for human review.
"""
    response = invoke_groq_messages(
        [
            SystemMessage(content="You are an expert travel planner."),
            HumanMessage(content=prompt),
        ],
        max_tokens=1500,
        run_name="Draft Itinerary Generation",
    )

    approval_request = (
        "Please review the generated draft itinerary. Approve it to create the "
        "final polished plan, or provide feedback for revision."
    )

    return {
        "itinerary": response.content,
        "approval_request": approval_request,
        "messages": [AIMessage(content="Draft itinerary created for human review.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


@traceable(name="Human-in-the-Loop Interrupt", run_type="chain", tags=["hitl-approval"])
def human_approval_agent(state: TravelState):
    review = interrupt(
        {
            "question": "Do you approve this itinerary?",
            "draft_itinerary": state.get("itinerary", ""),
            "approval_request": state.get("approval_request", ""),
            "selected_agents": state.get("selected_agents", []),
            "supervisor_reasoning": state.get("supervisor_reasoning", ""),
            "expected_response": {
                "approved": True,
                "feedback": "Optional revision feedback",
            },
        }
    )

    approved = bool(review.get("approved", False))
    human_feedback = str(review.get("feedback", "")).strip()

    return {
        "approved": approved,
        "human_feedback": human_feedback,
        "messages": [AIMessage(content="Human approval step completed.")],
    }


@traceable(name="Final Synthesis Agent", run_type="chain", tags=["final-agent", "polish"])
def final_agent(state: TravelState):
    if state.get("approved", False):
        review_instruction = (
            "The user approved the draft. Preserve its decisions while polishing it."
        )
    else:
        review_instruction = f"""
The user requested a revision. Apply this feedback carefully:
{state.get('human_feedback', '') or 'Improve the draft before finalizing it.'}
"""

    final_prompt = f"""
Generate the final travel response for the user.

Human Review:
{review_instruction}

User Request:
{state['user_query']}

Supervisor Constraints:
{state.get('trip_constraints', {})}

Flights:
{truncate_text(state.get('flight_results', ''), 800)}

Hotels:
{truncate_text(state.get('hotel_results', ''), 1000)}

Weather:
{truncate_text(state.get('weather_results', ''), 700)}

Budget Analysis:
{truncate_text(state.get('budget_results', ''), 800, preserve_tail=True)}

Draft Itinerary:
{truncate_text(state.get('itinerary', ''), 3500, preserve_tail=True)}

Format the final answer beautifully using these sections:
1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Day-by-Day Itinerary
6. Estimated Budget
7. Final Recommendations

Important:
- Be clear and practical.
- Mention that live flight APIs may not provide ticket prices when pricing is unavailable.
- Include weather-based travel advice.
- Keep the response useful for real travel planning.
- Incorporate the human feedback when revision was requested.
"""
    response = invoke_groq_messages(
        [
            SystemMessage(
                content="You are a professional AI travel booking assistant."
            ),
            HumanMessage(content=final_prompt),
        ],
        max_tokens=1800,
        run_name="Final Travel Plan Synthesis",
    )

    return {
        "final_response": response.content,
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =========================
# Supervisor Dynamic Routing
# =========================
ROUTE_MAP = {
    "guardrail_blocked": "guardrail_blocked",
    "flight_agent": "flight_agent",
    "hotel_agent": "hotel_agent",
    "weather_agent": "weather_agent",
    "budget_agent": "budget_agent",
    "itinerary_agent": "itinerary_agent",
}


def _selected_agents(state: TravelState) -> list[str]:
    selected = state.get("selected_agents", [])
    return [agent for agent in AGENT_ORDER if agent in selected]


def route_from_supervisor(state: TravelState) -> str:
    if not state.get("guardrail_allowed", True):
        return "guardrail_blocked"

    selected = _selected_agents(state)
    return selected[0] if selected else "itinerary_agent"


def route_after_agent(current_agent: str):
    def route(state: TravelState) -> str:
        selected = _selected_agents(state)
        current_index = AGENT_ORDER.index(current_agent)

        for next_agent in AGENT_ORDER[current_index + 1 :]:
            if next_agent in selected:
                return next_agent

        return "itinerary_agent"

    return route


# =========================
# Build StateGraph
# =========================
def build_travel_graph():
    graph = StateGraph(TravelState)

    graph.add_node("supervisor", supervisor_agent)
    graph.add_node("guardrail_blocked", guardrail_blocked_agent)
    graph.add_node("flight_agent", flight_agent)
    graph.add_node("hotel_agent", hotel_agent)
    graph.add_node("weather_agent", weather_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.add_node("itinerary_agent", itinerary_agent)
    graph.add_node("human_approval", human_approval_agent)
    graph.add_node("final_agent", final_agent)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route_from_supervisor, ROUTE_MAP)

    graph.add_conditional_edges(
        "flight_agent", route_after_agent("flight_agent"), ROUTE_MAP
    )
    graph.add_conditional_edges(
        "hotel_agent", route_after_agent("hotel_agent"), ROUTE_MAP
    )
    graph.add_conditional_edges(
        "weather_agent", route_after_agent("weather_agent"), ROUTE_MAP
    )
    graph.add_conditional_edges(
        "budget_agent", route_after_agent("budget_agent"), ROUTE_MAP
    )

    graph.add_edge("itinerary_agent", "human_approval")
    graph.add_edge("human_approval", "final_agent")
    graph.add_edge("final_agent", END)
    graph.add_edge("guardrail_blocked", END)

    return graph


# =========================
# Checkpointer initialization with fallback
# =========================
def init_checkpointer():
    """Attempt PostgresSaver if configured, otherwise fall back to MemorySaver."""
    db_url = get_formatted_database_url()

    if db_url:
        try:
            conn = psycopg.connect(
                db_url,
                autocommit=True,
                row_factory=dict_row,
            )
            postgres_saver = PostgresSaver(conn)
            postgres_saver.setup()
            logger.info("Connected to PostgreSQL checkpointer successfully.")
            return postgres_saver
        except Exception as exc:
            logger.warning(
                "PostgreSQL connection failed (%s). Falling back to MemorySaver.",
                exc,
            )

    logger.info("Using in-memory checkpointer (MemorySaver).")
    return MemorySaver()


checkpointer = init_checkpointer()
travel_graph = build_travel_graph().compile(checkpointer=checkpointer)


# =========================
# Serialization & Execution
# =========================
def _interrupt_payload(result: dict[str, Any]) -> dict[str, Any] | None:
    interrupts = result.get("__interrupt__", [])
    if not interrupts:
        return None

    first_interrupt = interrupts[0]
    payload = getattr(first_interrupt, "value", first_interrupt)
    return payload if isinstance(payload, dict) else {"value": payload}


def _serialize_result(
    result: dict[str, Any],
    thread_id: str,
    trace_id: str | None = None,
    trace_url: str | None = None,
) -> dict[str, Any]:
    messages = result.get("messages", [])
    last_message = messages[-1].content if messages else ""
    answer = result.get("final_response") or last_message
    interrupt_payload = _interrupt_payload(result)

    if interrupt_payload:
        answer = interrupt_payload.get("draft_itinerary") or result.get(
            "itinerary", ""
        )

    return {
        "success": True,
        "thread_id": thread_id,
        "answer": answer,
        "requires_approval": interrupt_payload is not None,
        "approval_request": (
            interrupt_payload.get("approval_request", "")
            if interrupt_payload
            else result.get("approval_request", "")
        ),
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "budget_results": result.get("budget_results", ""),
        "itinerary": (
            interrupt_payload.get("draft_itinerary", "")
            if interrupt_payload
            else result.get("itinerary", "")
        ),
        "selected_agents": result.get("selected_agents", []),
        "trip_constraints": result.get("trip_constraints", {}),
        "supervisor_reasoning": result.get("supervisor_reasoning", ""),
        "guardrail_allowed": result.get("guardrail_allowed", True),
        "guardrail_reason": result.get("guardrail_reason", ""),
        "approved": result.get("approved"),
        "human_feedback": result.get("human_feedback", ""),
        "llm_calls": result.get("llm_calls", 0),
        "trace_id": trace_id,
        "trace_url": trace_url,
    }


def _invoke_graph_with_trace(
    graph_input: Any,
    config: dict[str, Any],
) -> tuple[dict[str, Any], str | None, str | None]:
    """Execute travel_graph and capture LangSmith trace metadata when tracing is active."""
    if not (LANGSMITH_TRACING and LANGSMITH_API_KEY):
        return travel_graph.invoke(graph_input, config=config), None, None

    with collect_runs() as cb:
        result = travel_graph.invoke(graph_input, config=config)
        trace_id = None
        trace_url = None
        try:
            if cb.traced_runs:
                trace_id = str(cb.traced_runs[0].id)
                trace_url = get_langsmith_run_url(trace_id)
        except Exception as trace_exc:
            logger.warning("LangSmith trace capture warning: %s", trace_exc)
        return result, trace_id, trace_url


def run_travel_agent(user_input: str, thread_id: str | None = None) -> dict[str, Any]:
    """Start or continue a travel-planning thread and pause at human approval."""
    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    config = {
        "configurable": {"thread_id": thread_id},
        "run_name": "Travel Agent Planning Workflow",
        "tags": ["travel-agent", "travel-planner", "multi-agent"],
        "metadata": {
            "thread_id": thread_id,
            "user_query": user_input,
            "session_type": "initial_planning",
        },
    }

    initial_state = {
        "messages": [HumanMessage(content=user_input)],
        "user_query": user_input,
        "guardrail_allowed": True,
        "guardrail_reason": "",
        "selected_agents": [],
        "trip_constraints": _empty_constraints(),
        "supervisor_reasoning": "",
        "flight_results": "",
        "hotel_results": "",
        "weather_results": "",
        "budget_results": "",
        "itinerary": "",
        "approval_request": "",
        "approved": False,
        "human_feedback": "",
        "final_response": "",
        "llm_calls": 0,
    }

    result, trace_id, trace_url = _invoke_graph_with_trace(initial_state, config)
    return _serialize_result(result, thread_id, trace_id=trace_id, trace_url=trace_url)


def resume_travel_agent(
    thread_id: str,
    approved: bool,
    feedback: str = "",
) -> dict[str, Any]:
    """Resume the paused LangGraph thread after human approval or revision."""
    if not thread_id:
        raise ValueError("thread_id is required to resume a travel plan.")

    config = {
        "configurable": {"thread_id": thread_id},
        "run_name": "Travel Agent Human Approval Resume",
        "tags": ["travel-agent", "hitl-resume", "approved" if approved else "revision"],
        "metadata": {
            "thread_id": thread_id,
            "approved": approved,
            "feedback": feedback,
            "session_type": "human_approval_resume",
        },
    }

    resume_command = Command(
        resume={
            "approved": approved,
            "feedback": feedback.strip(),
        }
    )

    result, trace_id, trace_url = _invoke_graph_with_trace(resume_command, config)
    return _serialize_result(result, thread_id, trace_id=trace_id, trace_url=trace_url)


def get_thread_state(thread_id: str) -> dict[str, Any]:
    """Inspect state of a thread in the checkpointer."""
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = travel_graph.get_state(config)
    if not snapshot or not snapshot.values:
        return {
            "success": True,
            "thread_id": thread_id,
            "has_state": False,
            "is_interrupted": False,
            "next_nodes": [],
            "state_values": {},
        }

    return {
        "success": True,
        "thread_id": thread_id,
        "has_state": True,
        "is_interrupted": bool(snapshot.next),
        "next_nodes": list(snapshot.next or []),
        "state_values": {
            k: v for k, v in snapshot.values.items()
            if k != "messages"
        },
    }
