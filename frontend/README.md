# Travel Agent AI — Next.js 16 Frontend

Modern, high-performance web interface built with **Next.js 16** (App Router & Turbopack), **Tailwind CSS**, and **next-themes** (Dark & Light mode) integrated with the **FastAPI** Multi-Agent backend.

---

## Features

- **Next.js 16 App Router**: Ultra-fast SSR and static rendering with React 19.
- **Tailwind CSS & Modern UI**: Sleek glassmorphism panels, glowing ambient aurora mesh gradients, and responsive layout.
- **Dark & Light Mode**: Seamless theme switching using `next-themes` (Dark, Light, System) with smooth transitions.
- **Full FastAPI Integration**:
  - `POST /api/travel`: Start autonomous planning draft with Supervisor & Guardrails.
  - `POST /api/travel/approve`: Human-in-the-Loop review (Approve or Revise with feedback).
  - `GET /api/travel/state/{thread_id}`: Checkpointer state monitoring.
  - `GET /health`: Real-time backend connectivity status badge.
- **Supervisor Execution Trace**:
  - Live Guardrail status indicator (Passed / Blocked).
  - Reasoning explanations and agent assignment chips (Flights, Hotels, Weather, Budget, Itinerary).
  - Extracted trip constraints pills (Destination, Budget, Duration, Travel Style).
- **Human-in-the-Loop (HITL) Card**:
  - Attention-grabbing glowing review interface when graph execution pauses for human input.
  - Interactive revision feedback input with celebration confetti on approval.
- **Interactive Itinerary Viewer**:
  - Beautiful GitHub-flavored Markdown rendering with tables, lists, and checklists.
  - Tabbed switching between Integrated Itinerary and Raw Specialist Intelligence.
  - One-click markdown copy to clipboard and Print / PDF export.
- **MCP Tools Explorer Modal**:
  - Direct testing interface for OpenWeather, AviationStack, Tavily, and Destination Extraction endpoints.

---

## Quick Start

### 1. Start the FastAPI Backend (Port 8000)

```bash
cd backend
python main.py
```

Swagger API documentation will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 2. Start the Next.js 16 Frontend (Port 3000)

```bash
cd frontend
bun run dev
# or: npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Configuration

Environment variables can be configured in `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```
