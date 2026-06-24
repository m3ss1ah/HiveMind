"""
HiveMind — FastAPI Application Entry Point

Run with:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from backend.config import settings, check_credentials


# ---------------------------------------------------------------------------
# Lifespan (replaces deprecated @app.on_event)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once on startup, yields control, then runs cleanup on shutdown."""
    logger.info("🚀 Initializing HiveMind backend services...")
    logger.info(f"   Environment : {settings.ENVIRONMENT}")
    logger.info(f"   Tracked     : {settings.tracked_tickers_list}")

    # Eagerly import storage modules so connections initialize at startup
    from backend.storage.postgres import db_manager   # noqa: F401
    from backend.storage.qdrant_client import qdrant_manager  # noqa: F401
    from backend.storage.redis_client import redis_client  # noqa: F401

    logger.info("✓  All services initialized. HiveMind is ready.")
    yield
    logger.info("🛑 Shutting down HiveMind backend services...")


app = FastAPI(
    title="HiveMind — Autonomous Financial Intelligence",
    description=(
        "An agentic AI system that monitors live markets, detects anomalies, "
        "orchestrates multi-agent debates, and explains market events with cited evidence."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Register API Routers
# ---------------------------------------------------------------------------
from backend.routes.market import router as market_router    # noqa: E402
from backend.routes.agents import router as agents_router    # noqa: E402
from backend.routes.alerts import router as alerts_router    # noqa: E402

app.include_router(market_router)
app.include_router(agents_router)
app.include_router(alerts_router)


# ---------------------------------------------------------------------------
# System Routes
# ---------------------------------------------------------------------------
@app.get("/", tags=["system"])
async def root():
    """Root endpoint with API documentation links."""
    return {
        "status": "online",
        "project": "HiveMind",
        "version": "1.0.0",
        "timestamp": time.time(),
        "docs": "/docs",
        "endpoints": {
            "market": {
                "GET /api/market/quote/{ticker}": "Price quote + candle history",
                "GET /api/market/anomaly/{ticker}": "Single-ticker anomaly check",
                "POST /api/market/scan": "Scan multiple tickers for anomalies",
            },
            "agents": {
                "GET /api/agents/news/{ticker}": "Raw news articles",
                "GET /api/agents/news-intel/{ticker}": "AI news event summary",
                "GET /api/agents/sentiment/{ticker}": "Social sentiment analysis",
                "POST /api/agents/debate/trigger": "Full multi-agent debate pipeline",
                "POST /api/agents/chat": "Research RAG chat",
                "GET /api/agents/status": "Agent + infrastructure status",
            },
            "alerts": {
                "GET /api/alerts/": "List alert history",
                "GET /api/alerts/{id}": "Fetch single alert",
                "DELETE /api/alerts/{id}": "Delete alert",
            },
        },
    }


@app.get("/health", tags=["system"])
async def health_check():
    """
    Lightweight health probe.  Attempts quick pings to each backing service
    and reports their status without blocking on slow connections.
    """
    statuses: dict[str, str] = {}

    # --- PostgreSQL ---
    try:
        from backend.storage.postgres import db_manager
        statuses["postgres"] = "sqlite_fallback" if db_manager.is_sqlite else "connected"
    except Exception:
        statuses["postgres"] = "unreachable"

    # --- Qdrant ---
    try:
        from backend.storage.qdrant_client import qdrant_manager
        statuses["qdrant"] = "in_memory_fallback" if qdrant_manager.is_mock else "connected"
    except Exception:
        statuses["qdrant"] = "unreachable"

    # --- Redis ---
    try:
        from backend.storage.redis_client import redis_client
        statuses["redis"] = "in_memory_fallback" if redis_client.is_mock else "connected"
    except Exception:
        statuses["redis"] = "unreachable"

    # --- LLMs ---
    try:
        from backend.llm.groq_client import groq_client
        statuses["groq"] = "simulation" if groq_client.is_mock else "live"
    except Exception:
        statuses["groq"] = "unavailable"

    try:
        from backend.llm.gemini_client import gemini_client
        statuses["gemini"] = "simulation" if gemini_client.is_mock else "live"
    except Exception:
        statuses["gemini"] = "unavailable"

    all_healthy = all(v in ("connected", "live") for v in statuses.values())

    return {
        "status": "healthy" if all_healthy else "degraded (simulation mode)",
        "services": statuses,
        "timestamp": time.time(),
    }
