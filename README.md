# Travel_Agent AI — Multi-Agent Travel Planning System

[![Next.js](https://img.shields.io/badge/Next.js-16.4.5-black?logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.0-blue?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.2.2-FF6F00?logo=langchain)](https://github.com/langchain-ai/langgraph)
[![LangSmith](https://img.shields.io/badge/LangSmith-Observability-orange?logo=langchain)](https://smith.langchain.com/)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)](https://python.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?logo=tailwind-css)](https://tailwindcss.com/)
[![MCP](https://img.shields.io/badge/Model_Context_Protocol-1.28-7C3AED)](https://modelcontextprotocol.io/)

A production-ready, full-stack multi-agent travel planning system built with **LangGraph**, **FastAPI**, and **Next.js 16**. It leverages **Model Context Protocol (MCP)** domain adapters, an intelligent **Supervisor Agent with Input Guardrails**, interactive **Human-in-the-Loop (HITL)** approval workflows, and **LangSmith Observability** for real-time end-to-end tracing of all LLM calls and tool executions.

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [LangSmith Observability & LLM Tracing](#langsmith-observability--llm-tracing)
- [Key Features](#key-features)
  - [Frontend Highlights](#frontend-highlights)
  - [Backend & Agentic Core](#backend--agentic-core)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
  - [Option A: Docker Compose (Recommended)](#option-a-docker-compose-recommended--one-command-setup)
  - [Option B: Local Manual Setup](#option-b-local-manual-setup)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
  - [Travel Planner Endpoints](#travel-planner-endpoints)
  - [MCP & Specialist Tool Endpoints](#mcp--specialist-tool-endpoints)
  - [Health & System Endpoints](#health--system-endpoints)
- [How It Works (Workflow Lifecycle)](#how-it-works-workflow-lifecycle)
- [Troubleshooting & FAQs](#troubleshooting--faqs)
- [License](#license)

---

## Overview

Travel_Agent AI coordinates a network of specialized AI agents to handle every phase of trip planning. Instead of relying on a single monolithic prompt, tasks are dynamically delegated to domain experts:

1. **Input Guardrail**: Evaluates user prompts to block off-topic or malicious input before invoking downstream tools.
2. **Supervisor Agent**: Extracts structured trip parameters (destination, origin, duration, budget, travel style, preferences) and routes execution only to the necessary agents.
3. **Specialist Agents**:
   - **Flight Agent**: Interacts with the **AviationStack MCP** server to analyze airports, airlines, and route feasibility.
   - **Hotel Agent**: Utilizes **Tavily Search MCP** to retrieve real-time accommodation suggestions and neighborhoods.
   - **Weather Agent**: Gathers live weather conditions and 5-day forecasts via the **OpenWeather MCP** server.
   - **Budget Analyst**: Evaluates expense realism, identifies financial risk areas, and suggests money-saving adjustments.
   - **Itinerary Agent**: Compiles findings into an integrated, day-by-day travel plan draft.
4. **Human-in-the-Loop (HITL)**: Pauses execution via LangGraph interrupts, giving users full control to approve the draft or submit revisions before finalization.
5. **Final Polishing Agent**: Incorporates human feedback or polish instructions to create a publication-ready travel plan.
6. **LangSmith Observability**: Transparently streams execution runs, token usage, latency, and step-by-step reasoning trees directly to LangSmith with deep links provided in the UI.

---

## System Architecture

```mermaid
flowchart TD
    User["User / Browser"] <--> Frontend["Next.js 16 Web Application\n(Tailwind CSS, React 19, next-themes)"]
    Frontend <--> FastAPI["FastAPI REST Backend\n(Port 8000)"]

    subgraph LangGraphWorkflow["LangGraph Multi-Agent StateGraph"]
        FastAPI --> Supervisor["Supervisor Agent & Input Guardrail\n(Groq LLaMA 3.3 70B)"]
        Supervisor -- "Guardrail Blocked" --> BlockedNode["Guardrail Blocked Node\n(Safe message returned)"] --> EndNode([END])
        Supervisor -- "Valid Travel Request" --> FlightNode["Flight Agent\n(AviationStack MCP)"]
        FlightNode --> HotelNode["Hotel Agent\n(Tavily Search MCP)"]
        HotelNode --> WeatherNode["Weather Agent\n(OpenWeather MCP)"]
        WeatherNode --> BudgetNode["Budget Analyst Agent\n(Feasibility Assessment)"]
        BudgetNode --> ItineraryNode["Itinerary Agent\n(Draft Synthesizer)"]
        ItineraryNode --> HITLInterrupt{"HITL Interrupt\n(State Paused)"}
    end

    subgraph HumanApprovalFlow["Human-in-the-Loop Review"]
        HITLInterrupt -. "Requires Approval" .-> HITLCard["Frontend HITL Review Card\n(Approve or Revise with Feedback)"]
        HITLCard -. "Resume Command" .-> ResumeNode["POST /api/travel/approve"]
        ResumeNode --> FinalNode["Final Polishing Agent\n(Applies Feedback & Polishes)"]
        FinalNode --> EndNode
    end

    subgraph PersistenceLayer["State Persistence & Checkpointing"]
        PostgresCheckpointer[("PostgreSQL\nPostgresSaver")]
        MemoryCheckpointer[("In-Memory\nMemorySaver (Fallback)")]
    end

    subgraph ObservabilityLayer["LangSmith Observability & Telemetry"]
        LangSmith[("LangSmith Platform\nReal-time Traces, Tokens & Latency")]
    end

    LangGraphWorkflow -. Checkpoint .- PostgresCheckpointer
    LangGraphWorkflow -. Fallback .- MemoryCheckpointer
    LangGraphWorkflow -. "End-to-End Tracing" .-> LangSmith
    FastAPI -. "Telemetry & Run URLs" .-> LangSmith
    LangSmith -. "Trace URL Pill" .-> Frontend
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
│   ├── Input Guardrail Validation (LLM - llama-3.3-70b-versatile) [42ms, 230 tokens]
│   └── Supervisor Dynamic Routing Classifier (LLM - llama-3.3-70b-versatile) [68ms, 395 tokens]
├── Flight Specialist Agent
│   ├── AviationStack Query (MCP) [112ms]
│   └── Flight Specialist Reasoning (LLM - llama-3.3-70b-versatile) [210ms, 680 tokens]
├── Hotel Specialist Agent
│   └── Tavily Accommodation Search (MCP) [185ms]
├── Weather Specialist Agent
│   ├── Extract Destination (LLM) [35ms, 120 tokens]
│   ├── OpenWeather Current Weather (MCP) [90ms]
│   └── OpenWeather 5-Day Forecast (MCP) [105ms]
├── Budget Analyst Agent
│   └── Budget Feasibility Analysis (LLM - llama-3.3-70b-versatile) [195ms, 540 tokens]
├── Itinerary Specialist Agent
│   └── Draft Itinerary Generation (LLM - llama-3.3-70b-versatile) [420ms, 1,450 tokens]
└── Human-in-the-Loop Interrupt [State: Awaiting User Approval]
```

### In-App Trace Navigation

The Next.js frontend automatically receives the `trace_url` generated by LangSmith for each run. Inside the **Supervisor Execution Trace** card, a live **LangSmith Trace** badge allows developers and operators to jump straight to the exact execution trace in the LangSmith dashboard with a single click.

---

## Key Features

### Frontend Highlights

Built with **Next.js 16** (App Router & Turbopack), **React 19**, and **Tailwind CSS**:

- **Modern Glassmorphic UI**: Ambient aurora gradient backgrounds, translucent card layers, and responsive layouts for mobile and desktop.
- **Dark, Light & System Themes**: First-class theming via `next-themes` with instantaneous, flicker-free switching.
- **Supervisor Execution Trace**:
  - Live **Guardrail Status Badge** (Passed vs. Blocked).
  - Structured constraint pills displaying extracted Destination, Origin, Duration, Budget, and Travel Style.
  - Active specialist agent indicator chips with dynamic routing status and total LLM call counters.
- **Human-in-the-Loop Review Card**:
  - Highlights pending approval decisions with an animated attention state.
  - Interactive revision textarea for requesting custom adjustments (e.g., lower hotel budget, change travel dates).
  - Confetti burst animation upon draft approval.
- **Interactive Itinerary Viewer**:
  - GitHub-Flavored Markdown (GFM) renderer with formatted tables, lists, and checklists.
  - Tabbed interface to switch between the **Integrated Itinerary** and **Specialist Findings** (flights, hotels, weather, budget).
  - One-click copy-to-clipboard and native Print / PDF export buttons.
- **MCP Tools Explorer Modal**:
  - In-app utility to test individual backend MCP endpoints (Weather lookup, Natural-language Destination extraction, Hotel search, and MCP Server health checks).
- **Session Persistence**: Thread IDs are saved in browser `localStorage` to ensure state continuity across page reloads.

### Backend & Agentic Core

Built with **FastAPI 0.136**, **LangGraph 1.2**, and **Python 3.10+**:

- **Intelligent Supervisor Routing**: Analyzes user constraints with Groq `llama-3.3-70b-versatile` and dynamically activates only necessary specialist nodes.
- **Strict Input Guardrails**: Safeguards LLM execution against prompt injection, off-topic requests, and harmful instructions.
- **Model Context Protocol (MCP) Multi-Server Client**: Standardized tool integration via `langchain-mcp-adapters` supporting:
  - **Tavily MCP**: Accommodation and local search using `streamable_http`.
  - **AviationStack MCP**: Airport listings, flight data, and airline directories using `stdio` via `uvx`.
  - **OpenWeather MCP**: Live weather and 5-day meteorological forecast via `stdio` subprocess.
- **Resilient Checkpointing**: Session state stored using `PostgresSaver` when a PostgreSQL database is supplied, with transparent, automatic fallback to in-memory `MemorySaver`.
- **Async & Threading Safety**: Includes `nest_asyncio` integration and a Python 3.12+ `loop_factory` compatibility wrapper so synchronous LangGraph nodes can smoothly invoke async MCP tool clients.
- **OpenAPI / Swagger Documentation**: Auto-generated interactive documentation available at `/docs` and `/redoc`.

---

## Repository Structure

```text
LangGraph_Multi_Agent_MCP_Guardrail_HITL_Travel_System/
├── README.md                          # Main project documentation
├── docker-compose.yml                 # Multi-container orchestration (PostgreSQL, Backend, Frontend)
├── .env.example                       # Root environment template for Docker Compose
├── .dockerignore                      # Global Docker ignore rules
├── .gitignore                         # Git exclusion rules
├── backend/                           # FastAPI backend service
│   ├── Dockerfile                     # Backend container image definition (Python 3.12 + uv/uvx)
│   ├── .dockerignore                  # Backend Docker ignore rules
│   ├── main.py                        # FastAPI application entry point, CORS & routing
│   ├── config.py                      # Centralized configuration, paths & SSL certs
│   ├── requirements.txt               # Backend Python dependencies
│   ├── .env.example                   # Backend environment template
│   ├── routers/                       # Modular FastAPI API routers
│   │   ├── health.py                  # Health check & system architecture endpoints
│   │   ├── tools.py                   # Direct MCP & specialist tool endpoints
│   │   └── travel.py                  # Travel planning, approval, and state endpoints
│   ├── schemas/                       # Pydantic v2 data models & validation
│   │   ├── common.py                  # Health, system info, and error schemas
│   │   ├── tools.py                   # Schemas for weather, destination, hotels, flights
│   │   └── travel.py                  # Schemas for travel requests, responses, constraints
│   └── services/                      # Agent graph and tool adapter implementations
│       ├── graph.py                   # LangGraph StateGraph, nodes, edges & checkpointer
│       └── mcp_service.py             # MultiServerMCPClient & MCP tool bindings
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
        │   ├── layout.tsx             # Root layout with ThemeProvider
        │   └── page.tsx               # Main single-page interactive travel workspace
        ├── components/                # React UI components
        │   ├── Footer.tsx             # Footer with system status & metadata
        │   ├── HeroSection.tsx        # Hero banner with starter query chips
        │   ├── HitlReviewCard.tsx     # Human-in-the-Loop review card with confetti
        │   ├── ItineraryViewer.tsx    # GFM Markdown renderer with tabbed views & export
        │   ├── Navbar.tsx             # Navigation header with MCP Explorer & ThemeToggle
        │   ├── PlannerInput.tsx       # Prompt textarea with suggestion pills
        │   ├── SupervisorTrace.tsx    # Visual agent graph trace & constraints pills
        │   ├── ThemeProvider.tsx      # next-themes context provider wrapper
        │   ├── ThemeToggle.tsx        # Dark/Light/System theme switch button
        │   └── ToolsModal.tsx         # MCP tools testing modal
        └── lib/                       # Frontend utilities
            ├── api.ts                 # Typed fetch client connecting to FastAPI
            └── types.ts               # Shared TypeScript interfaces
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
- **PostgreSQL Database**: `localhost:5432` (database: `Travel_Agent`, user: `postgres`, password: `postgres`)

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
| `GROQ_API_KEY` | **Yes** | — | Groq API Key for running `llama-3.3-70b-versatile` across supervisor and agents. |
| `DATABASE_URL` | No | `None` | PostgreSQL connection URL (e.g., `postgresql://user:pass@host:5432/db`). Uses in-memory `MemorySaver` if omitted. |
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

### Travel Planner Endpoints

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

### MCP & Specialist Tool Endpoints

| Method | Path | Description | Example Payload |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/tools/weather` | Queries live weather and 5-day forecast via OpenWeather MCP. | `{"city": "Kyoto"}` |
| `POST` | `/api/tools/destination` | Extracts target city/country from conversational text. | `{"query": "I want to visit Tokyo next month"}` |
| `POST` | `/api/tools/hotels` | Searches accommodations via Tavily MCP. | `{"query": "Boutique hotels in Gion Kyoto"}` |
| `POST` | `/api/tools/flights` | Queries AviationStack MCP tools (`list_airports`, `list_airlines`). | `{"tool_name": "list_airports", "tool_args": {}}` |
| `GET` | `/api/tools/status` | Probes connectivity and tool listings for all configured MCP servers. | *None* |

---

### Health & System Endpoints

- `GET /health`: Returns service health, timestamp, active features, and configuration status for all external APIs.
- `GET /api/info`: Returns architecture specifications, agent listings, and active MCP servers.

---

## How It Works (Workflow Lifecycle)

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

    User->>UI: Enters travel prompt
    UI->>API: POST /api/travel
    API->>Sup: Evaluate guardrail & route
    alt Request Violates Guardrail
        Sup-->>API: Blocked (Off-topic / unsafe)
        API-->>UI: Guardrail explanation returned
    else Valid Travel Request
        Sup->>Specs: Dispatch tasks (Flights, Hotels, Weather, Budget)
        Specs-->>Itin: Aggregate domain results
        Itin->>HITL: Create draft & trigger interrupt()
        HITL-->>API: Paused execution state
        API-->>UI: Draft returned with requires_approval: true
        UI-->>User: Displays Draft & HITL Review Card
    end

    alt User Requests Revisions
        User->>UI: Submits revision feedback
        UI->>API: POST /api/travel/approve (approved: false, feedback: "...")
        API->>Final: Resumes with Command(resume={approved: false, feedback})
        Final-->>API: Revised final plan generated
        API-->>UI: Updated travel plan rendered
    else User Approves Plan
        User->>UI: Clicks "Approve & Polish Plan"
        UI->>API: POST /api/travel/approve (approved: true)
        API->>Final: Resumes with Command(resume={approved: true})
        Final-->>API: Polished final itinerary
        API-->>UI: Renders final itinerary with confetti celebration
    end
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