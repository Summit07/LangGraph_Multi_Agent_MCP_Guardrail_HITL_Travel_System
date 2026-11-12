# Travel_Agent AI — Multi-Agent Travel Planning System

[![Next.js](https://img.shields.io/badge/Next.js-16.4.5-black?logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.0-blue?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.2.2-FF6F00?logo=langchain)](https://github.com/langchain-ai/langgraph)
[![LangSmith](https://img.shields.io/badge/LangSmith-Observability-orange?logo=langchain)](https://smith.langchain.com/)
[![Ragas](https://img.shields.io/badge/Ragas-0.4.3_Evaluation-7C3AED?logo=python)](https://docs.ragas.io/)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)](https://python.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?logo=tailwind-css)](https://tailwindcss.com/)
[![MCP](https://img.shields.io/badge/Model_Context_Protocol-1.28-7C3AED)](https://modelcontextprotocol.io/)
[![Auth](https://img.shields.io/badge/JWT_Auth-Router_Rate_Limited-10B981?logo=jsonwebtokens)](https://jwt.io/)

A production-ready, full-stack multi-agent travel planning system built with **LangGraph**, **FastAPI**, and **Next.js 16**. It features **JWT Signup/Login Authentication** with **Router-Level Rate Limiting** (`5 req/min` on auth routes, `100 req/min` on all other routes), **Model Context Protocol (MCP)** domain adapters, an **8,000 TPM Context-Length Guardrail**, an intelligent **Supervisor Agent with Input Guardrails**, interactive **Human-in-the-Loop (HITL)** approval workflows, **LangSmith Observability**, and **Ragas Quantitative Evaluation**.

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [LangSmith Observability & LLM Tracing](#langsmith-observability--llm-tracing)
- [Ragas Quantitative Evaluation & Metrics](#ragas-quantitative-evaluation--metrics)
- [Key Features & Structural Flow](#key-features--structural-flow)
  - [Frontend Architecture & UI Flow](#frontend-architecture--ui-flow)
  - [Backend & Agentic Core Flow](#backend--agentic-core-flow)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
  - [Option A: Docker Compose (Recommended)](#option-a-docker-compose-recommended--one-command-setup)
  - [Option B: Local Manual Setup](#option-b-local-manual-setup)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
  - [Authentication Endpoints](#authentication-endpoints)
  - [Travel Planner Endpoints](#travel-planner-endpoints)
  - [Ragas Evaluation Endpoints](#ragas-evaluation-endpoints)
  - [MCP & Specialist Tool Endpoints](#mcp--specialist-tool-endpoints)
  - [Health & System Endpoints](#health--system-endpoints)
- [How It Works (Workflow Lifecycles)](#how-it-works-workflow-lifecycles)
  - [Lifecycle 1: Planning & Human-in-the-Loop Workflow](#lifecycle-1-multi-agent-travel-planning--human-in-the-loop-hitl-workflow)
  - [Lifecycle 2: Ragas Quantitative Evaluation Flow](#lifecycle-2-quantitative-ragas-evaluation--langsmith-trace-flow)
- [Troubleshooting & FAQs](#troubleshooting--faqs)
- [License](#license)

---

## Overview

Travel_Agent AI coordinates a network of specialized AI agents to handle every phase of trip planning behind a secure authenticated workspace:

1. **JWT Authentication & Router Rate Limiting**: Enforces mandatory signup/login (`PyJWT` + salted `scrypt` password hashing) before users can plan trips, chat, or invoke MCP/Ragas endpoints, backed by router-level sliding-window rate limits (`5 req/min` for `/api/auth/*`, `100 req/min` for all other routes).
2. **Input Guardrail & 8,000 TPM Context Guardrail**: Evaluates user prompts to block off-topic or malicious input before invoking downstream tools, while `GuardedChatGroq` trims oversized context length using `tiktoken` (`head + tail` preservation) to stay within Groq TPM budgets.
3. **Supervisor Agent**: Extracts structured trip parameters (destination, origin, duration, budget, travel style, preferences) and routes execution only to the necessary agents.
4. **Specialist Agents**:
   - **Flight Agent**: Interacts with the **AviationStack MCP** server to analyze airports, airlines, and route feasibility.
   - **Hotel Agent**: Utilizes **Tavily Search MCP** with structured compaction to retrieve concise accommodation suggestions and neighborhoods.
   - **Weather Agent**: Gathers live weather conditions and 5-day forecasts via the **OpenWeather MCP** server.
   - **Budget Analyst**: Evaluates expense realism, identifies financial risk areas, and suggests money-saving adjustments.
   - **Itinerary Agent**: Compiles findings into an integrated, day-by-day travel plan draft.
5. **Human-in-the-Loop (HITL)**: Pauses execution via LangGraph interrupts, giving users full control to approve the draft or submit revisions before finalization.
6. **Final Polishing Agent**: Incorporates human feedback or polish instructions to create a publication-ready travel plan.
7. **LangSmith Observability**: Transparently streams execution runs, token usage, latency, and step-by-step reasoning trees directly to LangSmith with deep links provided in the UI.
8. **Ragas Quantitative Evaluation**: Runs numeric scoring (0.0 to 1.0) assessing RAG faithfulness to specialist MCP context, user constraint satisfaction, itinerary feasibility, and multi-agent goal achievement. Ragas evaluator traces stream automatically to LangSmith.

---

## System Architecture

```mermaid
flowchart TD
    subgraph ClientLayer["Frontend Client Layer (Next.js 16 + React 19 + Tailwind CSS)"]
        Browser["User Browser / Traveler"]
        Navbar["Navbar Component\n(Live Backend Ping • User Badge & Logout • ThemeToggle)"]
        AuthGate["AuthGate Component\n(JWT Sign In / Sign Up Gate — Blocks Unauthenticated Access)"]
        PlannerInput["PlannerInput Component\n(Natural Language Prompt • Starter Chips)"]
        SupervisorTrace["SupervisorTrace Component\n(Guardrail Badge • Constraint Chips • LangSmith Pill)"]
        HITLCard["HitlReviewCard Component\n(Approval & Revision Form • Confetti Celebration)"]
        ItineraryViewer["ItineraryViewer Component\n(GFM Itinerary • Specialist Tabs • Ragas Score Button)"]
        ToolsModal["ToolsModal Component\n(MCP Explorer • Ragas System Benchmark Tab)"]

        Browser --> Navbar
        Browser --> AuthGate
        AuthGate -- "Authenticated (Bearer JWT)" --> PlannerInput
        PlannerInput --> SupervisorTrace
        SupervisorTrace --> HITLCard
        HITLCard --> ItineraryViewer
        Navbar -. "Open (Authenticated Only)" .- ToolsModal
    end

    subgraph APILayer["FastAPI 0.136 REST Layer (Port 8000)"]
        AuthRouter["POST /api/auth/signup, /login & GET /me\n(JWT Issue/Verify • 5 req/min Limit)"]
        TravelRouter["POST /api/travel\n(Workflow Initiation • JWT • 100 req/min)"]
        ApproveRouter["POST /api/travel/approve\n(HITL Resumption • JWT • 100 req/min)"]
        StateRouter["GET /api/travel/state/{thread_id}\n(Checkpoint Inspection • JWT • 100 req/min)"]
        EvalRouter["POST /api/evaluate & /benchmark\n(Ragas Scoring • JWT • 100 req/min)"]
        ToolsRouter["POST /api/tools/*\n(Direct MCP Endpoints • JWT • 100 req/min)"]
        HealthRouter["GET /health & /api/info\n(Public Diagnostics • 100 req/min)"]

        AuthGate --> AuthRouter
        PlannerInput --> TravelRouter
        HITLCard --> ApproveRouter
        SupervisorTrace -. Read State .- StateRouter
        ItineraryViewer --> EvalRouter
        ToolsModal --> ToolsRouter
        ToolsModal --> EvalRouter
        Navbar -. Heartbeat Ping .- HealthRouter
    end

    subgraph AgenticCore["LangGraph 1.2 Multi-Agent Core (StateGraph)"]
        Supervisor["Supervisor Agent & Input Guardrail\n(Groq openai/gpt-oss-120b + Fallback)"]
        BlockedNode["Guardrail Blocked Node\n(Safe rejection response)"]
        FlightNode["Flight Specialist Agent\n(Airport & Airline Intelligence)"]
        HotelNode["Hotel Specialist Agent\n(Compact Tavily Hotel Summaries)"]
        WeatherNode["Weather Specialist Agent\n(Current Conditions & 5-Day Forecast)"]
        BudgetNode["Budget Analyst Agent\n(Expense Realism & Financial Guardrails)"]
        ItineraryNode["Itinerary Agent\n(Day-by-Day Draft Synthesizer)"]
        HITLInterrupt{"LangGraph Interrupt\n(State Paused for User Review)"}
        FinalNode["Final Polishing Agent\n(Feedback Incorporation & Polishing)"]
        EndNode([END])

        TravelRouter --> Supervisor
        Supervisor -- "Guardrail Triggered (Off-topic/Unsafe)" --> BlockedNode --> EndNode
        Supervisor -- "Valid Travel Request" --> FlightNode
        FlightNode --> HotelNode
        HotelNode --> WeatherNode
        WeatherNode --> BudgetNode
        BudgetNode --> ItineraryNode
        ItineraryNode --> HITLInterrupt
        ApproveRouter --> FinalNode --> EndNode
    end

    subgraph LLMGuardrail["TPM Guardrail & LLM Service (llm_service.py)"]
        TPMGuardrail["GuardedChatGroq & 8,000 TPM Guardrail\n(tiktoken Head+Tail Trim • 413/429 Model Fallback)"]
        AgenticCore <--> TPMGuardrail
    end

    subgraph MCPServers["Model Context Protocol (MCP) Integration Layer"]
        AviationMCP["AviationStack MCP\n(stdio via uvx)"]
        TavilyMCP["Tavily Search MCP\n(streamable_http)"]
        WeatherMCP["OpenWeather MCP\n(stdio subprocess)"]

        FlightNode <--> AviationMCP
        HotelNode <--> TavilyMCP
        WeatherNode <--> WeatherMCP
        ToolsRouter <--> MCPServers
    end

    subgraph EvaluationSystem["Ragas 0.4.3 Quantitative Evaluation Engine"]
        RagasEngine["Ragas Evaluator Service\n(GuardedChatGroq + Sequential RunConfig)"]
        MetricFaith["Faithfulness\n(RAG Context Groundedness)"]
        MetricAdhere["Constraint Adherence\n(User Budget/Duration/Style)"]
        MetricFeas["Itinerary Feasibility\n(Geographic & Pacing Realism)"]
        MetricGoal["Agent Goal Accuracy\n(Holistic Multi-Agent Completion)"]

        EvalRouter <--> RagasEngine
        RagasEngine <--> TPMGuardrail
        RagasEngine --- MetricFaith
        RagasEngine --- MetricAdhere
        RagasEngine --- MetricFeas
        RagasEngine --- MetricGoal
    end

    subgraph PersistenceLayer["State Persistence, Users & Checkpointing"]
        PostgresCheckpointer[("PostgreSQL Database\nPostgresSaver & users Table")]
        MemoryCheckpointer[("Fallback Stores\nMemorySaver & .users_store.json")]

        AgenticCore -. Checkpoint .- PostgresCheckpointer
        AgenticCore -. Fallback .- MemoryCheckpointer
        AuthRouter -. Users .- PostgresCheckpointer
        AuthRouter -. Fallback .- MemoryCheckpointer
    end

    subgraph ObservabilityLayer["LangSmith Observability & Telemetry"]
        LangSmith[("LangSmith Platform\n(Unified Hierarchical Run Trees, Latency & Tokens)")]

        AgenticCore -. "Stream Execution Traces" .-> LangSmith
        RagasEngine -. "Stream Evaluator Traces" .-> LangSmith
        LangSmith -. "Trace URLs" .-> SupervisorTrace
        LangSmith -. "Trace URLs" .-> ItineraryViewer
        LangSmith -. "Trace URLs" .-> ToolsModal
    end
```

---

## LangSmith Observability & LLM Tracing

Travel_Agent AI includes deep, production-grade observability via [LangSmith](https://smith.langchain.com/). Every LLM call, agent decision, guardrail check, and MCP tool invocation is systematically tracked in a unified hierarchical run tree.

### What Is Monitored

- **Every LLM Call**:
  - `Input Guardrail Validation`: Prompt safety and off-topic classification.
  - `Supervisor Dynamic Routing Classifier`: Dynamic specialist agent selection and constraints extraction.
  - `Flight Specialist Reasoning`: AviationStack interpretation and airline guidance.
  - `Budget Feasibility Analysis`: Expense estimates and budget risk assessment.
  - `Draft Itinerary Generation`: Comprehensive day-by-day travel plan drafting.
  - `Final Travel Plan Synthesis`: Final itinerary generation incorporating human approval or revisions.
  - `Extract Destination`: Natural-language destination parsing for weather queries.
- **Model Parameters & Metrics**: Prompt tokens, completion tokens, total token usage, temperature, latency, and status codes.
- **Tool Invocations (MCP)**:
  - `Tavily Accommodation Search (MCP)`
  - `AviationStack Query (MCP)`
  - `OpenWeather Current Weather (MCP)`
  - `OpenWeather 5-Day Forecast (MCP)`
- **Human-in-the-Loop Traces**: Track when graph execution was interrupted, the pending decision state, and when it resumed with human feedback.
- **Session Continuity**: Every trace is stamped with `thread_id`, session metadata, environment tags, and run names.

### Unified LangSmith Run Tree Example

```text
Travel_Agent Planning Workflow (LangGraph)
├── Supervisor Agent (Guardrails & Dynamic Routing)
│   ├── Input Guardrail Validation (LLM - openai/gpt-oss-120b) [42ms, 230 tokens]
│   └── Supervisor Dynamic Routing Classifier (LLM - openai/gpt-oss-120b) [68ms, 395 tokens]
├── Flight Specialist Agent
│   ├── AviationStack Query (MCP) [112ms]
│   └── Flight Specialist Reasoning (LLM - openai/gpt-oss-120b) [210ms, 680 tokens]
├── Hotel Specialist Agent
│   └── Tavily Accommodation Search (MCP) [185ms]
├── Weather Specialist Agent
│   ├── Extract Destination (LLM) [35ms, 120 tokens]
│   ├── OpenWeather Current Weather (MCP) [90ms]
│   └── OpenWeather 5-Day Forecast (MCP) [105ms]
├── Budget Analyst Agent
│   └── Budget Feasibility Analysis (LLM - openai/gpt-oss-120b) [195ms, 540 tokens]
├── Itinerary Specialist Agent
│   └── Draft Itinerary Generation (LLM - openai/gpt-oss-120b) [420ms, 1,450 tokens]
└── Human-in-the-Loop Interrupt [State: Awaiting User Approval]
```

### In-App Trace Navigation

The Next.js frontend automatically receives the `trace_url` generated by LangSmith for each run. Inside the **Supervisor Execution Trace** card, a live **LangSmith Trace** badge allows developers and operators to jump straight to the exact execution trace in the LangSmith dashboard with a single click.

---

## Ragas Quantitative Evaluation & Metrics

Travel_Agent AI incorporates [Ragas](https://docs.ragas.io/) (Retrieval Augmented Generation Assessment) to provide quantitative, automated evaluation for the entire multi-agent travel planning pipeline.

### The Dual-Layer Quality Paradigm: LangSmith + Ragas

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            AI AGENT OBSERVABILITY & EVALUATION             │
├──────────────────────────────────────┬──────────────────────────────────────┤
│       LangSmith (Visibility)         │         Ragas (Quality Scoring)      │
│  "What happened in the system?"      │  "How good is the generated output?" │
├──────────────────────────────────────┼──────────────────────────────────────┤
│ • Step-by-step agent execution trees │ • Factual grounding score (0.0 - 1.0)│
│ • Token usage & latency per node     │ • Constraint satisfaction rate       │
│ • Prompts & raw tool responses       │ • Day-by-day practical feasibility   │
│ • State transitions & HITL pauses    │ • Multi-agent goal fulfillment       │
│ • Pinpoints WHERE errors occurred    │ • Quantifies OUTPUT EXCELLENCE       │
└──────────────────────────────────────┴──────────────────────────────────────┘
```

> **Automatic LangSmith Trace Integration & Rate-Limit Protection**: Because Ragas is built on LangChain, evaluators configured with `LangchainLLMWrapper(GuardedChatGroq(...))` automatically forward their evaluator prompts, rationale, and score verdicts to LangSmith while executing sequentially via `RunConfig(max_workers=1, max_retries=3, max_wait=60)` and enforcing the pre-flight 8,000 TPM context guardrail on every internal Ragas LLM call. Every evaluation run returns both a **numeric score (0.0 – 1.0)** and a direct **`langsmith_trace_url`** link to inspect the evaluator LLM reasoning.

### Configured Ragas Metrics

| Metric | Category | Target | Description |
| :--- | :--- | :--- | :--- |
| **`faithfulness`** | RAG Groundedness | $\ge 75\%$ | Measures factual alignment between claims made in the synthesized travel itinerary and retrieved specialist MCP tool contexts (flights from AviationStack, hotels from Tavily, weather from OpenWeather, budget data) without hallucinating fictional prices or amenities. |
| **`constraint_adherence`** | User Satisfaction | $\ge 80\%$ | Evaluates whether the generated plan strictly satisfies the user's budget ceiling, duration, origin, destination, and travel style preferences. |
| **`itinerary_feasibility`** | Actionability & Scheduling | $\ge 75\%$ | Assesses whether daily itineraries are realistically sequenced by geography and practical for actual travel pacing without impossible intra-day transit times. |
| **`agent_goal_accuracy`** | Multi-Agent Goal Achievement | $\ge 80\%$ | Quantifies how comprehensively the coordinated multi-agent team fulfilled the traveler's core planning intent. |

### CLI Evaluation Runner (`backend/evaluate_system.py`)

A dedicated CLI evaluation tool allows developers and CI/CD pipelines to benchmark or evaluate plans from the terminal:

```bash
# 1. Run the full multi-agent benchmark suite (all standard cases)
python backend/evaluate_system.py --benchmark

# 2. Run benchmark on 1 case (quick smoke test)
python backend/evaluate_system.py --benchmark --limit 1

# 3. Output benchmark results as structured JSON (for CI/CD pipelines)
python backend/evaluate_system.py --benchmark --limit 1 --json

# 4. List all active evaluation metrics and definitions
python backend/evaluate_system.py --list-metrics

# 5. Evaluate a custom query and generated plan against retrieved MCP context
python backend/evaluate_system.py \
  --query "Plan 3 days in Rome under $800" \
  --plan "Day 1: Colosseum ($20), YellowSquare hostel ($55/night)... Total: $620." \
  --context "Colosseum admission is 18 EUR. Roma 72h transit pass is 24 EUR."
```

#### Sample Benchmark CLI Output:
```text
==============================================================================
          RAGAS SYSTEM BENCHMARK EVALUATION REPORT
==============================================================================
  Benchmark Cases Evaluated: 1
  Overall System Score:      89.60%
  System Status:             PASSED (1/1 cases passed)

------------------------------------------------------------------------------
  LANGSMITH OBSERVABILITY TRACE
------------------------------------------------------------------------------
  LangSmith Project:   Travel_Agent-travel-system
  Tracing Active:      True
  LangSmith Trace URL: https://smith.langchain.com/o/default/projects/p/Travel_Agent-travel-system?runId=...

------------------------------------------------------------------------------
  SYSTEM-WIDE AVERAGE METRICS
------------------------------------------------------------------------------
  agent_goal_accuracy       : [██████████████████░░]  89.0% (0.890)
  constraint_adherence      : [██████████████████░░]  92.0% (0.920)
  faithfulness              : [██████████████████░░]  88.0% (0.880)
  itinerary_feasibility     : [██████████████████░░]  90.0% (0.900)
==============================================================================
```

### In-App UI Evaluation Capabilities

1. **Ragas Evaluation Tab in Tools Explorer**: Click **MCP Tools** in the navigation header, select the **Ragas Evaluation** tab, choose between running standard system benchmarks or custom plan assessments, and view interactive metric progress bars, status badges, and direct LangSmith trace links.
2. **One-Click Itinerary Evaluator**: Inside the finalized or draft travel plan card (`ItineraryViewer`), click the **Ragas Score** button to automatically run the 4 Ragas metrics on the active itinerary and its retrieved specialist findings.

---

## Key Features & Structural Flow

### Frontend Architecture & UI Flow

Built with **Next.js 16** (App Router & Turbopack), **React 19**, **Tailwind CSS 3.4**, and **Lucide React**:

```
[User Browser]
       │
       ▼
┌──────────────────┐
│  Navbar & Theme  │─── Polling /health Heartbeat ───► [FastAPI Port 8000 (100 req/min)]
└────────┬─────────┘
         │ (If Unauthenticated: Blocks Planner, Chat, Tools & Ragas)
         ▼
┌──────────────────┐
│     AuthGate     │─── Sign In / Create Account ────► POST /api/auth/login|signup (5 req/min)
└────────┬─────────┘    └── Receives Bearer JWT Token + Validates GET /api/auth/me
         │ (Authenticated Session)
         ▼
┌──────────────────┐
│  PlannerInput    │─── Natural Language Prompt ─────► POST /api/travel (JWT • 100 req/min)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ SupervisorTrace  │◄── Guardrail Status & Chips ──── Extracted Trip Constraints & LLM Calls
└────────┬─────────┘    └── LangSmith Deep Link Pill
         │
         ▼ (If requires_approval: true)
┌──────────────────┐
│  HitlReviewCard  │─── User Feedback / Approval ────► POST /api/travel/approve (JWT • 100 req/min)
└────────┬─────────┘    └── Confetti Celebration on Approval
         │
         ▼
┌──────────────────┐
│ ItineraryViewer  │─── Tab 1: Integrated GFM Plan ─── Copy / Print / PDF Export
└────────┬─────────┘─── Tab 2: Specialist Findings ─── Flights, Hotels, Weather, Budget
         │
         ▼
┌──────────────────┐
│ Ragas Score Card │─── One-Click Evaluation ────────► POST /api/evaluate (JWT • 100 req/min)
└──────────────────┘    └── 4 Numeric Metric Progress Bars + LangSmith Trace URL
```

1. **JWT Login & Signup Gate (`AuthGate.tsx` & `lib/api.ts`)**:
   - **Strict Access Gate**: Without a valid authenticated session, visitors only see the header, sign-in/sign-up screen (`AuthGate`), and footer — trip planning, HITL approval chat, MCP tool execution, and Ragas evaluation are blocked until logged in.
   - **Session Lifecycle & Security**: Exchanges credentials via `POST /api/auth/signup` or `POST /api/auth/login`, stores the JWT and user profile in `localStorage`, verifies client-side JWT `exp` claims and `GET /api/auth/me` on mount, automatically attaches `Authorization: Bearer <token>` on protected calls, signs out automatically on `401 Unauthorized`, surfaces `429 Retry-After` feedback cleanly, and isolates saved conversation thread IDs per user (`travel_agent_thread_id_${user.id}`).

2. **Navigation & Global Controls (`Navbar.tsx` & `ThemeToggle.tsx`)**:
   - **Live Backend Heartbeat Pill**: Performs periodic 30-second health pings against `GET /health` to display live connectivity status (`FastAPI Live` with pulsing green dot, `FastAPI Offline` in red, or `Connecting...` in amber).
   - **Authenticated User Badge & Logout**: Displays the signed-in user's display name/email and Logout action, and shows the **MCP Tools & Ragas Explorer** trigger only when authenticated.
   - **Interactive API Documentation Shortcut**: Direct link to the backend's interactive Swagger OpenAPI UI (`/docs`).
   - **Flicker-Free Theming**: System-aware Dark, Light, and System themes powered by `next-themes`.

3. **Query Intake & Starter Chips (`HeroSection.tsx` & `PlannerInput.tsx`)**:
   - Expressive hero banner with pre-crafted starter query chips (e.g., *"3 days in Rome under $800"*, *"5-day Kyoto & Osaka cultural tour"*, *"Bali family resort getaway"*).
   - Multi-line conversational prompt textarea with keyboard submission (`Enter` to submit, `Shift+Enter` for newline).
   - Automatically disables new submissions while an active workflow is paused at the Human-in-the-Loop review gate to prevent out-of-order state overwrites.

4. **Supervisor Execution Trace (`SupervisorTrace.tsx`)**:
   - **Real-Time Guardrail Pill**: Clearly indicates whether the prompt passed safety and travel-domain validation or was blocked by the input guardrail.
   - **Structured Trip Constraint Badges**: Displays extracted parameters parsed by the supervisor: Destination, Origin, Duration, Budget, Travel Style, and Special Preferences.
   - **Specialist Agent Indicators**: Color-coded badges with dynamic icons for `flight_agent` (AviationStack), `hotel_agent` (Tavily), `weather_agent` (OpenWeather), `budget_agent`, and `itinerary_agent`.
   - **Telemetry & Trace Link**: Displays total LLM calls executed during the workflow and includes a direct **LangSmith Trace** badge linking to the exact execution trace run tree.

5. **Human-in-the-Loop Approval Gate (`HitlReviewCard.tsx`)**:
   - Visual alert indicating that the agent network has drafted an itinerary and is paused waiting for traveler review.
   - Interactive revision textarea allowing travelers to request changes (e.g., *"Find a cheaper hotel in Shinjuku"*, *"Swap Day 3 for a museum visit"*).
   - Dual actions: **Approve & Polish Plan** (which triggers a celebratory `canvas-confetti` burst and finalizes the plan) or **Request Revisions** (which resumes the workflow with feedback).

6. **Integrated Itinerary Viewer (`ItineraryViewer.tsx`)**:
   - **GitHub-Flavored Markdown (GFM)**: Renders headers, daily schedules, tables, bulleted lists, and cost breakdowns with responsive typography.
   - **Tabbed Specialist Data View**: Switch between the unified **Integrated Itinerary** and raw domain intelligence tabs displaying flight feasibility from AviationStack, accommodations from Tavily, meteorological data from OpenWeather, and financial analysis from the Budget Analyst.
   - **Document Utilities**: One-click clipboard copy with status feedback and native browser Print / PDF export styling.
   - **One-Click Ragas Evaluation Scorecard**: Embedded directly in the header. Clicking **Ragas Score** invokes `POST /api/evaluate` to score the generated plan across the 4 Ragas metrics, rendering an inline quality report with percentage progress bars and a direct link to the LangSmith evaluation trace.

7. **MCP Tools & Ragas Evaluation Explorer (`ToolsModal.tsx`)**:
   - Full-featured testbench modal with dedicated tabs:
     - **Weather MCP**: Direct city meteorological lookup via OpenWeather.
     - **Extract Destination**: NLP extraction of target destinations from unstructured text.
     - **Tavily Hotels**: Direct accommodation query via Tavily Search.
     - **Server Status**: Connectivity and live tool verification across all configured MCP servers.
     - **Ragas Evaluation**: Switch between running the standard multi-case benchmark suite (1, 2, or 3 scenarios) or evaluating custom query/plan pairs with visual score breakdown cards.

8. **Browser Extension Noise Protection (`layout.tsx` & `ThemeProvider.tsx`)**:
   - Includes a pre-hydration header guard and React lifecycle listener that intercepts third-party wallet/browser-extension unhandled rejections and console warnings (e.g., MetaMask `inpage.js` session errors) so Next.js dev logs and error overlays stay clean.

---

### Backend & Agentic Core Flow

Built strictly as a REST API service with **FastAPI 0.136**, **LangGraph 1.2.2**, **Python 3.10+ / 3.12**, **PyJWT 2.15.1**, and **Ragas 0.4.3** (all legacy Jinja2/HTML template serving removed; the Next.js app handles 100% of the UI while `GET /` returns clean API metadata):

1. **Router-Level Sliding-Window Rate Limiting (`backend/services/rate_limiter.py`)**:
   - Every router attaches an in-memory per-client-IP (`X-Forwarded-For` / `request.client.host`) 60-second `SlidingWindowRateLimiter` dependency that emits `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` response headers (exposed via CORS) and rejects bursts with HTTP `429 Too Many Requests`:
   - **Authentication Routes (`auth_rate_limiter`)**: **5 requests/minute** (`AUTH_RATE_LIMIT_PER_MIN=5`) on `POST /api/auth/signup`, `POST /api/auth/login`, and `GET /api/auth/me`.
   - **Application & Diagnostic Routes (`api_rate_limiter`)**: **100 requests/minute** (`API_RATE_LIMIT_PER_MIN=100`) across `/api/travel*`, `/api/tools*`, `/api/evaluate*`, `/health`, `/api/info`, and `/`.

2. **JWT Authentication & Protected API Access (`backend/services/auth_service.py` & `backend/routers/auth.py`)**:
   - Issues HS256 JWT access tokens via `PyJWT==2.15.1` (`create_access_token`) with configurable expiration (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, default `1440` minutes / 24h).
   - Secures credentials with 16-byte randomly salted `hashlib.scrypt` (`n=16384, r=8, p=1, dklen=32`) and constant-time comparison (`hmac.compare_digest`).
   - Persists user accounts in the PostgreSQL `users` table when `DATABASE_URL` connects, with automatic fallback to `backend/.users_store.json` if Postgres is omitted or unreachable.
   - Enforces `Depends(get_current_user)` (`HTTPBearer`) across all `/api/travel*`, `/api/tools*`, and `/api/evaluate*` endpoints so unauthenticated callers are blocked with `401 Unauthorized` while `GET /`, `GET /health`, `GET /api/info`, `POST /api/auth/signup`, and `POST /api/auth/login` remain reachable.

3. **Input Guardrail & Dynamic Supervisor Routing**:
   - The user query first enters `supervisor_node` powered by Groq (`GROQ_MODEL`, defaulting to `openai/gpt-oss-120b`).
   - Evaluates the query against safety criteria (guardrail against prompt injection, malicious instructions, or off-topic non-travel domains).
   - If blocked, execution routes to `guardrail_blocked_node`, returning a safe polite rejection and stopping further tool or LLM execution.
   - If allowed, extracts structured constraints (`TripConstraints`) and selects which specialist agent nodes must fire.

4. **8,000 TPM Context Guardrail & Resilience (`backend/services/llm_service.py`)**:
   - **Pre-Flight Token Budgeting (`apply_tpm_context_guardrail`)**: Uses offline `tiktoken` (`cl100k_base`) encoding (with conservative character-ratio fallback) to measure prompt tokens + `max_tokens` against `GROQ_TPM_LIMIT` (default `8000` on Groq's on-demand tier) before sending any request.
   - **Context-Preserving Trimming**:
     - If multi-turn conversation history exceeds the budget, oldest intermediate turns are dropped first (FIFO sliding window) while keeping `SystemMessage`s and the latest user request intact.
     - If a single prompt still exceeds the budget, **`trim_text_to_tokens`** preserves both the **opening ~45%** (user query, constraints, task role) and **trailing ~55%** (output formatting schemas, human feedback, Ragas target sample), inserting a clean middle-trim marker instead of slicing off trailing instructions.
   - **`GuardedChatGroq` Sync & Async Guard**: Subclasses `ChatGroq` overriding both `_generate` and `_agenerate`, passes `reasoning_effort="low"` on `openai/gpt-oss-*` models to avoid excess reasoning-token burn, retries with tighter compaction on HTTP `413`, and automatically falls back across `GROQ_FALLBACK_MODELS` (`llama-3.3-70b-versatile`, `llama-3.1-8b-instant`) on `413` or `429` TPM limits.
   - **MCP Output Compaction**: [`format_tavily_hotels`](file:///home/summit/Music/LangGraph_Multi_Agent_MCP_Guardrail_HITL_Travel_System/backend/services/llm_service.py) strips massive HTML/JSON `raw_content` payloads into concise hotel bullets (`<= 2,000` chars), and specialist agents bound digests with `preserve_tail=True`.

5. **Model Context Protocol (MCP) Multi-Server Client**:
   - Managed via `langchain-mcp-adapters` in `backend/services/mcp_service.py`.
   - **AviationStack MCP**: Subprocess execution via `uvx aviationstack-mcp` using `stdio` for airport listings, airline routes, and flight data.
   - **Tavily MCP**: HTTP streaming connection via `streamable_http` to `https://mcp.tavily.com/mcp` for accommodation recommendations and neighborhood intelligence.
   - **OpenWeather MCP**: Python subprocess running `openweather-mcp` via `stdio` for real-time temperature, conditions, and 5-day forecasts.

6. **Specialist Agents**:
   - **Flight Agent**: Queries AviationStack tools to assess routing feasibility, nearby hubs, and carrier options.
   - **Hotel Agent**: Queries Tavily MCP and formats compact accommodation highlights via `format_tavily_hotels`.
   - **Weather Agent**: Extracts the target destination and queries OpenWeather MCP for current conditions and forecasts.
   - **Budget Analyst**: Analyzes lodging, transit, food, and activity costs against the user's budget ceiling.
   - **Itinerary Agent**: Aggregates all specialist findings into a cohesive, structured draft travel itinerary.

7. **Human-in-the-Loop Interrupt & Checkpointing**:
   - LangGraph's `interrupt({"approval_request": ...})` suspends workflow execution right after the draft itinerary is generated.
   - State values are persisted to PostgreSQL (`PostgresSaver`) when `DATABASE_URL` is configured, or in-memory (`MemorySaver`) fallback.
   - When the user submits approval or revision feedback via `POST /api/travel/approve`, the checkpointer resumes graph execution using `Command(resume={"approved": ..., "feedback": ...})`.
   - **Final Polishing Agent**: Incorporates the user's revision notes or final polish instructions to synthesize a finalized itinerary.

8. **Ragas Quantitative Evaluation Engine**:
   - Implemented in `backend/services/ragas_service.py` using `ragas==0.4.3`.
   - Four specialized metrics: `faithfulness`, `constraint_adherence`, `itinerary_feasibility`, and `agent_goal_accuracy`.
   - Executes sequentially with rate-limit retries (`RunConfig(max_workers=1, max_retries=3, max_wait=60)`) and routes evaluator calls through `LangchainLLMWrapper(GuardedChatGroq(...))` so every prompt honors the `8,000` TPM guardrail and streams automatically to LangSmith.
   - Surfaces evaluation via REST endpoints (`/api/evaluate`, `/api/evaluate/benchmark`, `/api/evaluate/metrics`) and CLI (`backend/evaluate_system.py`).

9. **Concurrency & Python 3.12+ Async Compatibility**:
   - Includes `nest_asyncio.apply()` and a custom `_safe_asyncio_run` wrapper to resolve Python 3.12+ `loop_factory` conflicts between FastAPI, Uvicorn, and synchronous LangGraph nodes invoking asynchronous MCP client tools.

---

## Repository Structure

```text
LangGraph_Multi_Agent_MCP_Guardrail_HITL_Travel_System/
├── README.md                          # Main project documentation
├── docker-compose.yml                 # Multi-container orchestration (PostgreSQL, Backend, Frontend)
├── .env.example                       # Root environment template for Docker Compose
├── .dockerignore                      # Global Docker ignore rules
├── .gitignore                         # Git exclusion rules
├── backend/                           # FastAPI REST backend service
│   ├── Dockerfile                     # Backend container image definition (Python 3.12 + uv/uvx)
│   ├── .dockerignore                  # Backend Docker ignore rules
│   ├── main.py                        # FastAPI API entry point, CORS (rate-limit headers), Swagger & routers
│   ├── evaluate_system.py             # CLI runner for Ragas multi-agent benchmark & evaluation
│   ├── config.py                      # Centralized config, JWT, rate-limit, Groq TPM, DB & LangSmith settings
│   ├── requirements.txt               # Backend Python dependencies (LangGraph, FastAPI, PyJWT, Ragas, MCP)
│   ├── .env.example                   # Backend environment template
│   ├── routers/                       # Modular FastAPI API routers
│   │   ├── auth.py                    # Signup, login & /me endpoints (5 req/min sliding window)
│   │   ├── health.py                  # Health check & system architecture endpoints (100 req/min)
│   │   ├── tools.py                   # Protected MCP & specialist tool endpoints (JWT • 100 req/min)
│   │   ├── travel.py                  # Protected planning, HITL approval & state endpoints (JWT • 100 req/min)
│   │   └── evaluation.py              # Protected Ragas evaluation & benchmark endpoints (JWT • 100 req/min)
│   ├── schemas/                       # Pydantic v2 data models & validation
│   │   ├── auth.py                    # Signup, login, public user & JWT token response schemas
│   │   ├── common.py                  # Health, system info, and error schemas
│   │   ├── tools.py                   # Schemas for weather, destination, hotels, flights
│   │   ├── travel.py                  # Schemas for travel requests, responses, constraints
│   │   └── evaluation.py              # Schemas for Ragas metrics, single plan eval & benchmarks
│   └── services/                      # Agent graph, auth, rate-limit, guardrails & tool services
│       ├── auth_service.py            # scrypt password hashing, PyJWT tokens & Postgres/JSON user store
│       ├── rate_limiter.py            # Sliding-window IP rate limiter (5 req/min auth, 100 req/min API)
│       ├── llm_service.py             # GuardedChatGroq, 8k TPM tiktoken guardrail, MCP compaction & fallback
│       ├── graph.py                   # LangGraph StateGraph, nodes, edges & checkpointer
│       ├── mcp_service.py             # MultiServerMCPClient & MCP tool bindings
│       └── ragas_service.py           # Ragas metrics engine, RunConfig, benchmarks & LangSmith bridge
└── frontend/                          # Next.js 16 web application
    ├── Dockerfile                     # Multi-stage standalone production container image
    ├── .dockerignore                  # Frontend Docker ignore rules
    ├── package.json                   # Frontend npm packages & build scripts
    ├── next.config.mjs                # Next.js configuration (standalone output & rewrites)
    ├── tailwind.config.ts             # Tailwind CSS design system & custom aurora gradients
    ├── tsconfig.json                  # TypeScript compiler options
    ├── postcss.config.mjs             # PostCSS plugins
    ├── README.md                      # Frontend-specific documentation
    ├── .env.local                     # Frontend environment variables (API URL)
    └── src/
        ├── app/                       # Next.js App Router
        │   ├── globals.css            # Custom CSS utilities & glassmorphism styles
        │   ├── layout.tsx             # Root layout with ThemeProvider & browser-extension error guard
        │   └── page.tsx               # Auth-gated travel workspace (renders AuthGate until signed in)
        ├── components/                # React UI components
        │   ├── AuthGate.tsx           # JWT Sign In / Create Account form blocking unauthenticated use
        │   ├── Footer.tsx             # Footer with system status & metadata
        │   ├── HeroSection.tsx        # Hero banner with starter query chips
        │   ├── HitlReviewCard.tsx     # Human-in-the-Loop review card with confetti
        │   ├── ItineraryViewer.tsx    # GFM Markdown renderer with tabs, export & Ragas score card
        │   ├── Navbar.tsx             # Header with live status, user badge, logout & gated MCP trigger
        │   ├── PlannerInput.tsx       # Prompt textarea with suggestion pills
        │   ├── SupervisorTrace.tsx    # Visual agent graph trace, constraint pills & LangSmith badge
        │   ├── ThemeProvider.tsx      # next-themes context provider & extension error guard
        │   ├── ThemeToggle.tsx        # Dark/Light/System theme switch button
        │   └── ToolsModal.tsx         # MCP tools & Ragas benchmark testing modal
        └── lib/                       # Frontend utilities
            ├── api.ts                 # Fetch client with Bearer JWT injection, /auth/* calls & 401/429 handling
            └── types.ts               # Shared TypeScript interfaces (travel, auth, evaluation & rate limits)
```

---

## Prerequisites

- **Docker & Docker Compose** (Recommended): Docker Engine 20+ and Docker Compose v2+ (e.g. Docker Desktop on macOS/Windows, or Docker Engine on Linux).
- **Python**: Version `3.10` or higher (`3.11` / `3.12` fully supported for local development).
- **Node.js**: Version `18.18+` or `20.0+` (or [Bun](https://bun.sh/) `1.0+`).
- **uv / uvx**: Fast Python package runner required for running the `aviationstack-mcp` stdio tool. (Pre-installed inside Docker, or install locally via [astral.sh/uv](https://astral.sh/uv)):
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # or on Windows:
  # powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
- **API Keys**:
  - [Groq API Key](https://console.groq.com/) (**Required** for LLM orchestration)
  - [Tavily API Key](https://app.tavily.com/) (For accommodation and web searches)
  - [AviationStack API Key](https://aviationstack.com/) (For flight/airport tools)
  - [OpenWeather API Key](https://openweathermap.org/api) (For weather tools)
  - PostgreSQL Database URL (Optional: defaults to in-memory checkpointer if omitted)

---

## Quick Start

### Option A: Docker Compose (Recommended — One Command Setup)

The fastest and most reliable way to spin up the entire system including **PostgreSQL**, **FastAPI Backend**, and **Next.js 16 Frontend**:

```bash
# 1. Clone repository and enter project root
git clone https://github.com/your-username/LangGraph_Multi_Agent_MCP_Guardrail_HITL_Travel_System.git
cd LangGraph_Multi_Agent_MCP_Guardrail_HITL_Travel_System

# 2. Copy the environment template and set your API keys
cp .env.example .env
# Edit .env and supply your GROQ_API_KEY (and optional Tavily / Weather / Aviation keys)

# 3. Build and launch all containers
docker compose up --build
```

To run in detached mode in the background:
```bash
docker compose up -d --build
```

Services will be immediately accessible at:
- **Next.js 16 Frontend UI**: [http://localhost:3000](http://localhost:3000)
- **FastAPI Backend**: [http://localhost:8000](http://localhost:8000)
- **Interactive Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **PostgreSQL Database**: `localhost:5434` (configurable via `POSTGRES_PORT`; database: `Travel_Agent`, user: `postgres`, password: `postgres`)

Useful Docker Compose commands:
```bash
# View aggregated service logs
docker compose logs -f

# View backend logs only
docker compose logs -f backend

# Stop all containers
docker compose down

# Stop containers and remove persistent database volumes
docker compose down -v
```

---

### Option B: Local Manual Setup

If you prefer running services directly on your host machine without Docker:

#### 1. Backend Setup

Open a terminal and navigate to the project directory:

##### Linux / macOS:
```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install backend dependencies
pip install -r backend/requirements.txt

# 3. Create your environment configuration file
cp backend/.env.example backend/.env
# Edit backend/.env and populate your GROQ_API_KEY and other tool keys

# 4. Start the FastAPI server
python backend/main.py
# or using uvicorn directly:
# uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

##### Windows (PowerShell):
```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install backend dependencies
pip install -r backend\requirements.txt

# 3. Create your environment configuration file
Copy-Item backend\.env.example backend\.env
# Open and edit backend\.env with your API keys

# 4. Start the FastAPI server
python backend\main.py
```

The FastAPI backend will start at [http://127.0.0.1:8000](http://127.0.0.1:8000).

#### 2. Frontend Setup

In a second terminal window:

```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies (using Bun or npm)
bun install
# or: npm install

# Start the Next.js development server
bun run dev
# or: npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

> [!TIP]
> The frontend is pre-configured to communicate with `http://127.0.0.1:8000` via `frontend/.env.local`. If your backend runs on a different port or host, update `NEXT_PUBLIC_API_URL` accordingly.

---

## Environment Variables

### Backend (`backend/.env` or root `.env`)

| Variable | Required | Default | Description |
| :--- | :---: | :---: | :--- |
| `GROQ_API_KEY` | **Yes** | — | Groq API Key for running LLM inference across supervisor, specialists, and Ragas evaluators. |
| `GROQ_MODEL` | No | `openai/gpt-oss-120b` | Primary Groq model used across the multi-agent pipeline and Ragas evaluators. |
| `GROQ_FALLBACK_MODELS` | No | `llama-3.3-70b-versatile,llama-3.1-8b-instant` | Comma-separated fallback Groq models automatically used if the primary hits `413` or `429` TPM limits. |
| `GROQ_TPM_LIMIT` | No | `8000` | Single-prompt TPM guardrail threshold (enforces head+tail context trimming via `tiktoken` before hitting Groq). |
| `DATABASE_URL` | No | `None` (`.env` sets `localhost:5434`) | PostgreSQL connection URL (host `.env`: `postgresql://postgres:postgres@localhost:5434/Travel_Agent?sslmode=disable`; Docker Compose overrides host to `postgres:5432`). Falls back to `MemorySaver` + `backend/.users_store.json` if omitted or unreachable. |
| `POSTGRES_USER` | No | `postgres` | PostgreSQL superuser used by the `postgres` Docker Compose service. |
| `POSTGRES_PASSWORD` | No | `postgres` | PostgreSQL password used by the `postgres` Docker Compose service. |
| `POSTGRES_DB` | No | `Travel_Agent` | PostgreSQL database name created automatically on container initialization. |
| `POSTGRES_PORT` | No | `5434` | Host-side published PostgreSQL port for Docker Compose (`localhost:5434` → container `5432`). |
| `JWT_SECRET_KEY` | Recommended | Dev fallback string | Secret key used to sign HS256 JWT access tokens. Always override with a strong random secret in production. |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | No | `1440` | JWT access token lifetime in minutes (`1440` = 24 hours). |
| `AUTH_RATE_LIMIT_PER_MIN` | No | `5` | Per-IP sliding-window limit (req/min) enforced by `auth_rate_limiter` on `/api/auth/*`. |
| `API_RATE_LIMIT_PER_MIN` | No | `100` | Per-IP sliding-window limit (req/min) enforced by `api_rate_limiter` on all other API & health routes. |
| `TAVILY_API_KEY` | Recommended | `None` | Tavily API Key for live hotel search and neighborhood intelligence via Tavily MCP. |
| `AVIATION_STACK_API_KEY` | Recommended | `None` | AviationStack API Key for flight, airline, and airport data via AviationStack MCP. |
| `OPENWEATHER_API_KEY` | Recommended | `None` | OpenWeather API Key for live weather conditions and 5-day forecasts. |
| `LANGSMITH_TRACING` | Recommended | `false` | Enable/disable LangSmith observability tracing across all LLM nodes and MCP tools. |
| `LANGSMITH_API_KEY` | Recommended | `None` | LangSmith API key for exporting traces and telemetry to LangChain / LangSmith. |
| `LANGSMITH_PROJECT` | No | `Travel_Agent-travel-system` | Target project or workspace name under which runs are grouped in LangSmith. |
| `LANGSMITH_ENDPOINT` | No | `https://api.smith.langchain.com` | LangSmith API ingest endpoint. |

### Frontend (`frontend/.env.local`)

| Variable | Required | Default | Description |
| :--- | :---: | :---: | :--- |
| `NEXT_PUBLIC_API_URL` | No | `http://127.0.0.1:8000` | Base URL of the FastAPI backend service. |

---

## API Reference

All endpoints emit sliding-window rate-limit headers (`X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`) and return `HTTP 429` with `Retry-After` when exceeded. Protected routes require `Authorization: Bearer <access_token>`.

### Authentication Endpoints

> Public signup/login endpoints (`/api/auth/me` requires Bearer JWT) • Rate limit: **5 req/min per IP** (`AUTH_RATE_LIMIT_PER_MIN=5`)

#### 1. Register New Account
`POST /api/auth/signup`

Creates a new traveler account (hashes password with salted `scrypt`, stores user in PostgreSQL `users` table or `backend/.users_store.json` fallback) and returns a signed HS256 JWT token (`201 Created`). Returns `409 Conflict` if the email already exists.

**Request Payload:**
```json
{
  "name": "Alex Rivera",
  "email": "alex@example.com",
  "password": "SecurePass123!"
}
```

**Response Payload (`201 Created`):**
```json
{
  "success": true,
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400,
  "user": {
    "id": "usr_4a8f9c1b2e3d4f5a",
    "name": "Alex Rivera",
    "email": "alex@example.com",
    "created_at": "2026-11-11T10:30:00Z"
  }
}
```

#### 2. Sign In
`POST /api/auth/login`

Authenticates an existing traveler account and returns a JWT bearer token (`200 OK`, or `401 Unauthorized` on invalid credentials).

**Request Payload:**
```json
{
  "email": "alex@example.com",
  "password": "SecurePass123!"
}
```

#### 3. Get Current Authenticated User
`GET /api/auth/me`

Validates the `Authorization: Bearer <token>` header and returns the `UserPublic` profile (`id`, `name`, `email`, `created_at`).

---

### Travel Planner Endpoints

> Requires `Authorization: Bearer <token>` (`401 Unauthorized` without valid JWT) • Rate limit: **100 req/min per IP** (`API_RATE_LIMIT_PER_MIN=100`)

#### 1. Generate Travel Plan Draft
`POST /api/travel`

Initiates the multi-agent workflow. The supervisor validates input, coordinates specialist agents, and drafts an itinerary. Execution pauses at the Human-in-the-Loop review stage.

**Request Payload:**
```json
{
  "message": "Plan a 5-day cultural trip to Kyoto and Osaka from Singapore on a $2,000 budget.",
  "thread_id": "optional_custom_thread_id"
}
```

**Response Payload (`200 OK`):**
```json
{
  "success": true,
  "thread_id": "user_4a8f9c1b2e",
  "answer": "Draft itinerary markdown...",
  "requires_approval": true,
  "approval_request": "Please review the generated draft itinerary. Approve it or provide feedback.",
  "flight_results": "Flight options and airline recommendations...",
  "hotel_results": "Recommended ryokans and hotels...",
  "weather_results": "Expected autumn temperatures (14°C - 20°C)...",
  "budget_results": "Estimated breakdown: Flights 40%, Lodging 35%, Activities 25%...",
  "itinerary": "Draft itinerary markdown...",
  "selected_agents": ["flight_agent", "hotel_agent", "weather_agent", "budget_agent", "itinerary_agent"],
  "trip_constraints": {
    "destination": "Kyoto and Osaka",
    "origin": "Singapore",
    "duration": "5 days",
    "budget": "$2,000",
    "travel_style": "cultural",
    "special_preferences": []
  },
  "supervisor_reasoning": "Selected full specialist agent suite for comprehensive planning.",
  "guardrail_allowed": true,
  "guardrail_reason": "",
  "approved": null,
  "human_feedback": "",
  "llm_calls": 6,
  "trace_id": "0194e4a0-7b21-7290-a541-efc543210123",
  "trace_url": "https://smith.langchain.com/o/default/projects/p/Travel_Agent-travel-system?runId=0194e4a0-7b21-7290-a541-efc543210123"
}
```

#### 2. Approve or Revise Draft (HITL)
`POST /api/travel/approve`

Resumes a paused LangGraph thread. If `approved: true`, the final agent polishes the plan into a complete itinerary. If `approved: false`, revision feedback is incorporated to update the travel plan.

**Request Payload (Approval):**
```json
{
  "thread_id": "user_4a8f9c1b2e",
  "approved": true,
  "feedback": ""
}
```

**Request Payload (Revision):**
```json
{
  "thread_id": "user_4a8f9c1b2e",
  "approved": false,
  "feedback": "Please swap the Day 3 temple visits for a food tour in Dotonbori."
}
```

#### 3. Inspect Thread Checkpoint State
`GET /api/travel/state/{thread_id}`

Retrieves the raw checkpoint values and execution status from the LangGraph checkpointer.

---

### Ragas Evaluation Endpoints

> Requires `Authorization: Bearer <token>` • Rate limit: **100 req/min per IP**

#### 1. Evaluate Travel Plan or Checkpoint
`POST /api/evaluate`

Executes Ragas quantitative evaluation on a single travel plan or automatically extracts and evaluates checkpoint state for a given `thread_id`.

**Request Payload (Explicit Query & Response):**
```json
{
  "query": "Plan a 3-day budget trip to Rome under $800",
  "response": "Day 1: Colosseum ($20), YellowSquare Rome hostel ($55/night)... Total: $620.",
  "contexts": [
    "Colosseum ticket 18 EUR. Roma 72h transit pass 24 EUR. Flight round-trip JFK to FCO $450."
  ]
}
```

**Request Payload (Via Checkpoint Thread ID):**
```json
{
  "thread_id": "user_4a8f9c1b2e"
}
```

**Response Payload (`200 OK`):**
```json
{
  "success": true,
  "query": "Plan a 3-day budget trip to Rome under $800",
  "overall_score": 0.885,
  "metrics": [
    {
      "name": "faithfulness",
      "score": 0.91,
      "passed": true,
      "description": "Measures factual alignment with retrieved MCP tool contexts.",
      "reason": "Itinerary statements verified against retrieved agent contexts without hallucination."
    },
    {
      "name": "constraint_adherence",
      "score": 0.94,
      "passed": true,
      "description": "Evaluates satisfaction of budget, duration, origin, and style constraints.",
      "reason": "All primary trip parameters were satisfied in the synthesized travel schedule."
    },
    {
      "name": "itinerary_feasibility",
      "score": 0.86,
      "passed": true,
      "description": "Assesses geographic sequencing and day-by-day practical travel pacing.",
      "reason": "Activities are geographically clustered with feasible transit logistics."
    },
    {
      "name": "agent_goal_accuracy",
      "score": 0.83,
      "passed": true,
      "description": "Quantifies multi-agent fulfillment of the traveler's core planning goals.",
      "reason": "Pipeline produced a cohesive, actionable itinerary satisfying traveler intent."
    }
  ],
  "faithfulness_score": 0.91,
  "constraint_adherence_score": 0.94,
  "itinerary_feasibility_score": 0.86,
  "agent_goal_accuracy_score": 0.83,
  "langsmith_run_id": "0194e4b2-c321-7290-a541-efc543210456",
  "langsmith_trace_url": "https://smith.langchain.com/o/default/projects/p/Travel_Agent-travel-system?runId=0194e4b2-c321-7290-a541-efc543210456"
}
```

#### 2. Run Full System Benchmark
`POST /api/evaluate/benchmark`

Executes Ragas evaluation across a multi-scenario travel benchmark suite (family cultural trip, luxury romantic holiday, budget weekend getaway) and computes aggregate system-level scores.

**Request Payload:**
```json
{
  "limit": 3
}
```

**Response Payload (`200 OK`):**
```json
{
  "success": true,
  "total_cases": 3,
  "overall_benchmark_score": 0.896,
  "average_scores": {
    "faithfulness": 0.880,
    "constraint_adherence": 0.920,
    "itinerary_feasibility": 0.900,
    "agent_goal_accuracy": 0.890
  },
  "case_results": [
    {
      "case_id": "kyoto_osaka_culture_5d",
      "title": "5-Day Cultural Trip to Kyoto & Osaka ($2,000)",
      "query": "Plan a 5-day cultural trip to Kyoto and Osaka from Singapore on a $2,000 budget...",
      "overall_score": 0.896,
      "metrics": {
        "faithfulness": 0.88,
        "constraint_adherence": 0.92,
        "itinerary_feasibility": 0.90,
        "agent_goal_accuracy": 0.89
      },
      "passed": true
    }
  ],
  "langsmith_project": "Travel_Agent-travel-system",
  "langsmith_trace_url": "https://smith.langchain.com/o/default/projects/p/Travel_Agent-travel-system?runId=...",
  "summary": "TripMate AI passed 3/3 benchmark scenarios with an overall quality rating of 89%."
}
```

#### 3. List Evaluation Metrics
`GET /api/evaluate/metrics`

Returns metadata, target thresholds, and definitions for all active Ragas evaluators.

---

### MCP & Specialist Tool Endpoints

> Requires `Authorization: Bearer <token>` • Rate limit: **50 req/min per IP**

| Method | Path | Description | Example Payload |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/tools/weather` | Queries live weather and 5-day forecast via OpenWeather MCP. | `{"city": "Kyoto"}` |
| `POST` | `/api/tools/destination` | Extracts target city/country from conversational text. | `{"query": "I want to visit Tokyo next month"}` |
| `POST` | `/api/tools/hotels` | Searches accommodations via Tavily MCP. | `{"query": "Boutique hotels in Gion Kyoto"}` |
| `POST` | `/api/tools/flights` | Queries AviationStack MCP tools (`list_airports`, `list_airlines`). | `{"tool_name": "list_airports", "tool_args": {}}` |
| `GET` | `/api/tools/status` | Probes connectivity and tool listings for all configured MCP servers. | *None* |

---

### Health & System Endpoints

> Public endpoints (no JWT required) • Rate limit: **50 req/min per IP**

- `GET /`: Root JSON endpoint returning API name, version, running status, and links to `/docs`, `/redoc`, and `/health`.
- `GET /health`: Returns service health, timestamp, active features, and configuration status for all external APIs.
- `GET /api/info`: Returns architecture specifications, agent listings, and active MCP servers.

---

## How It Works (Workflow Lifecycles)

### Lifecycle 1: Multi-Agent Travel Planning & Human-in-the-Loop (HITL) Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User as Traveler
    participant UI as Next.js 16 UI
    participant API as FastAPI Backend
    participant Sup as Supervisor & Guardrail
    participant Specs as Specialist Agents (MCP)
    participant Itin as Itinerary Agent
    participant HITL as LangGraph Checkpointer
    participant Final as Final Polishing Agent

    User->>UI: Signs up or signs in via AuthGate
    UI->>API: POST /api/auth/signup or /login (5 req/min)
    API-->>UI: Signed HS256 JWT access_token
    User->>UI: Enters travel prompt (Authorized: Bearer JWT)
    UI->>API: POST /api/travel {message, thread_id} (100 req/min)
    API->>Sup: Evaluate input guardrail & extract constraints
    alt Request Violates Guardrail (Off-Topic or Unsafe)
        Sup-->>API: Guardrail blocked response
        API-->>UI: Displays safety rejection & advice
    else Valid Travel Planning Request
        Sup->>Specs: Dispatch tasks (Flight MCP, Hotel MCP, Weather MCP, Budget)
        Specs-->>Itin: Aggregate specialist intelligence & facts
        Itin->>HITL: Draft integrated schedule & trigger interrupt()
        HITL-->>API: Paused execution state with checkpoint
        API-->>UI: Returns draft with requires_approval: true
        UI-->>User: Displays Draft Itinerary & HitlReviewCard
    end

    alt User Requests Revisions
        User->>UI: Enters custom revision feedback
        UI->>API: POST /api/travel/approve {thread_id, approved: false, feedback: "..."}
        API->>Final: Resumes with Command(resume={approved: false, feedback})
        Final-->>API: Revised final itinerary synthesized
        API-->>UI: Updated final plan rendered in ItineraryViewer
    else User Approves Plan
        User->>UI: Clicks "Approve & Polish Plan"
        UI->>API: POST /api/travel/approve {thread_id, approved: true}
        API->>Final: Resumes with Command(resume={approved: true})
        Final-->>API: Finalized, polished itinerary synthesized
        API-->>UI: Renders finalized plan with confetti celebration
    end
```

### Lifecycle 2: Quantitative Ragas Evaluation & LangSmith Trace Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Traveler / Operator / CI Pipeline
    participant UI as Next.js 16 UI (ItineraryViewer / ToolsModal)
    participant API as FastAPI Backend (/api/evaluate)
    participant Ragas as Ragas Service (RunConfig max_workers=1)
    participant Guard as GuardedChatGroq (8k TPM Guardrail)
    participant Smith as LangSmith Observability Platform

    User->>UI: Clicks "Ragas Score" on Itinerary (or runs benchmark in modal)
    UI->>API: POST /api/evaluate {query, response, contexts, thread_id}
    API->>Ragas: evaluate_single_plan(query, response, contexts)
    Note over Ragas,Guard: Pre-bounds response (3,500 chars) & contexts (1,200 chars, preserve_tail)

    rect rgb(245, 240, 255)
        Note over Ragas,Guard: Metric 1: RAG Faithfulness (Pre-flight tiktoken trim <= 8,000 TPM)
        Ragas->>Guard: _Faithfulness.evaluate() [Claims vs. Specialist Contexts]
        Guard-->>Smith: Stream evaluator prompts, tokens & latency
        Guard->>Ragas: Faithfulness score (0.0 - 1.0)
    end

    rect rgb(240, 248, 255)
        Note over Ragas,Guard: Metric 2: User Constraint Adherence
        Ragas->>Guard: _AspectCritic(constraint_adherence).evaluate() [Budget, Duration, Style]
        Guard-->>Smith: Stream evaluator prompts, tokens & latency
        Guard->>Ragas: Constraint adherence score (0.0 - 1.0)
    end

    rect rgb(240, 255, 245)
        Note over Ragas,Guard: Metric 3: Itinerary Feasibility
        Ragas->>Guard: _AspectCritic(itinerary_feasibility).evaluate() [Geographic Sequencing & Pacing]
        Guard-->>Smith: Stream evaluator prompts, tokens & latency
        Guard->>Ragas: Feasibility score (0.0 - 1.0)
    end

    rect rgb(255, 250, 240)
        Note over Ragas,Guard: Metric 4: Multi-Agent Goal Accuracy
        Ragas->>Guard: _AgentGoalAccuracyWithoutReference.evaluate() [Holistic Goal Fulfillment]
        Guard-->>Smith: Stream evaluator prompts, tokens & latency
        Guard->>Ragas: Goal accuracy score (0.0 - 1.0)
    end

    Smith-->>Ragas: Generates Run ID & returns LangSmith Trace URL
    Ragas-->>API: EvaluationResponse {overall_score, metrics, langsmith_trace_url}
    API-->>UI: HTTP 200 OK (Evaluation Report Payload)
    UI-->>User: Renders score progress bars, status badge & one-click LangSmith trace link
```

---

## Troubleshooting & FAQs

### 1. `GROQ_API_KEY is missing`
Ensure you have created `backend/.env` (or a `.env` in the repository root) containing a valid `GROQ_API_KEY`. Get one for free from the [Groq Console](https://console.groq.com/).

### 2. `uvx was not found` when running Flight Agent
The AviationStack MCP server runs via `uvx`. Install the `uv` toolchain by following the instructions at [astral.sh/uv](https://astral.sh/uv). Once installed, ensure `uv` and `uvx` are accessible in your system `PATH`.

### 3. PostgreSQL connection failed; using MemorySaver
If `DATABASE_URL` is omitted or invalid, the system automatically falls back to an in-memory checkpointer (`MemorySaver`). The app remains fully functional; thread checkpoints will simply reset if the FastAPI server process restarts.

### 4. CORS errors in the browser
The FastAPI server is pre-configured with `CORSMiddleware` allowing `*` origins for development. If you are deploying to production, update `allow_origins` in `backend/main.py` with your frontend domain.

### 5. Frontend cannot reach backend
Ensure the backend is running on `http://127.0.0.1:8000`. If running on a different port, create or update `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

### 6. Docker Compose error: `ports are not available ... 0.0.0.0:5432: bind: address already in use`
If a local PostgreSQL service or another container is already bound to port `5432` on your host, `docker-compose.yml` defaults the published host port to `5434` via `POSTGRES_PORT` while keeping internal Docker container communication on `postgres:5432`. You can customize the host port anytime in `.env`:
```env
POSTGRES_PORT=5434
```

### 7. Groq `413 Request too large` or `429 rate_limit_exceeded` (8,000 TPM Limit)
Free-tier Groq `on_demand` models (such as `openai/gpt-oss-120b`) enforce an **8,000 TPM** cap. `backend/services/llm_service.py` enforces a pre-flight `tiktoken` guardrail that trims middle context while retaining instructions (`apply_tpm_context_guardrail`) and falls back through `GROQ_FALLBACK_MODELS` (`llama-3.3-70b-versatile,llama-3.1-8b-instant`). If you upgrade to a Dev Tier or use a higher-TPM model, adjust `GROQ_TPM_LIMIT` and `GROQ_MODEL` in `.env`.

### 8. `401 Unauthorized` or `429 Too Many Requests` Rate Limit Errors
All planning, HITL approval, MCP tool, and Ragas evaluation routes require a valid Bearer JWT (`Authorization: Bearer <token>`); sign in through the UI (`AuthGate`) or obtain a token via `POST /api/auth/login`. The frontend clears expired sessions automatically on `401`. If you exceed **`5 req/min`** on `/api/auth/*` or **`100 req/min`** on other API routes, the backend returns HTTP `429` with `Retry-After` and `X-RateLimit-*` headers; wait briefly before retrying (or configure `AUTH_RATE_LIMIT_PER_MIN` / `API_RATE_LIMIT_PER_MIN` in `.env`).
