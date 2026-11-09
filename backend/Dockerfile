# ==============================================================================
# Travel_Agent AI - Backend Dockerfile (FastAPI + LangGraph + MCP)
# ==============================================================================
FROM python:3.12-slim

# Install essential system dependencies (curl for healthchecks, ca-certificates for TLS)
RUN apt-get update && apt-get install --no-install-recommends -y \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv and uvx from official Astral binary image (required for AviationStack MCP)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Environment settings
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# Install Python dependencies first for optimal Docker layer caching
COPY requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend application code
COPY . /app/backend

# Expose backend API port
EXPOSE 8000

# Health check using Python urllib
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

# Launch FastAPI with uvicorn bound to 0.0.0.0:8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
