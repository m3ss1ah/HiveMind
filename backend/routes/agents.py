"""
/api/agents — News, sentiment, debate (bull/bear/judge), and research chat.
"""
import time

from fastapi import APIRouter, HTTPException
from loguru import logger

from backend.agents.news_agent import news_intel_agent
from backend.agents.sentiment_agent import sentiment_agent
from backend.agents.bull_agent import bull_agent
from backend.agents.bear_agent import bear_agent
from backend.agents.judge_agent import judge_agent
from backend.agents.research_agent import research_agent
from backend.pipeline.ingestor import data_ingestor
from backend.schemas import (
    DebateTriggerRequest,
    DebateResponse,
    ChatRequest,
    ChatResponse,
    SentimentResponse,
    NewsResponse,
    NewsIntelResponse,
)

router = APIRouter(prefix="/api/agents", tags=["agents"])


# ---------------------------------------------------------------------------
# News
# ---------------------------------------------------------------------------
@router.get("/news/{ticker}", response_model=NewsResponse)
async def get_news(ticker: str, limit: int = 8):
    """Fetch raw news articles for a ticker via yfinance + NewsAPI."""
    ticker = ticker.strip().upper()
    articles = data_ingestor.get_ticker_news(ticker, limit=limit)
    return NewsResponse(ticker=ticker, articles=articles, count=len(articles))


@router.get("/news-intel/{ticker}", response_model=NewsIntelResponse)
async def get_news_intel(ticker: str):
    """
    Run the News Intelligence Agent — fetches articles, embeds them into
    the vector store, and returns an LLM-generated event summary.
    """
    ticker = ticker.strip().upper()
    logger.info(f"GET /api/agents/news-intel/{ticker}")
    result = news_intel_agent.analyze_event(ticker)
    return NewsIntelResponse(
        ticker=ticker,
        summary=result.get("summary", ""),
        event_type=result.get("event_type", "Unknown"),
        affected_tickers=result.get("affected_tickers", [ticker]),
        severity_score=result.get("severity_score", 5),
    )


# ---------------------------------------------------------------------------
# Sentiment
# ---------------------------------------------------------------------------
@router.get("/sentiment/{ticker}", response_model=SentimentResponse)
async def get_sentiment(ticker: str):
    """Run the Sentiment Agent for a ticker (FinBERT simulation)."""
    ticker = ticker.strip().upper()
    result = sentiment_agent.evaluate_sentiment(ticker)
    return SentimentResponse(ticker=ticker, **result)


# ---------------------------------------------------------------------------
# Full Debate Pipeline (the main event)
# ---------------------------------------------------------------------------
@router.post("/debate/trigger", response_model=DebateResponse)
async def trigger_debate(req: DebateTriggerRequest):
    """
    Orchestrate the full multi-agent debate pipeline:
      1. News Intelligence Agent → event summary
      2. Sentiment Agent → social momentum
      3. Bull Agent → bullish thesis (isolated)
      4. Bear Agent → bearish thesis (isolated)
      5. Judge Agent → calibrated verdict
    Returns the complete explainability payload.
    """
    ticker = req.ticker.strip().upper()
    logger.info(f"POST /api/agents/debate/trigger  ticker={ticker}")
    start = time.time()

    # Step 1: News Intelligence
    news = news_intel_agent.analyze_event(ticker)
    event_summary = news.get("summary", "No event summary available.")

    # Step 2: Sentiment
    sentiment = sentiment_agent.evaluate_sentiment(ticker)

    # Step 3: Bull thesis (isolated)
    bull = bull_agent.formulate_thesis(ticker, event_summary)

    # Step 4: Bear thesis (isolated)
    bear = bear_agent.formulate_thesis(ticker, event_summary)

    # Step 5: Judge verdict
    verdict = judge_agent.evaluate_debate(ticker, bull, bear)

    elapsed = round(time.time() - start, 2)
    logger.info(f"Full debate pipeline for {ticker} completed in {elapsed}s.")

    # Persist to database
    _persist_alert(ticker, news, bull, bear, verdict, sentiment)

    return DebateResponse(
        ticker=ticker,
        news=news,
        sentiment=sentiment,
        bull=bull,
        bear=bear,
        verdict=verdict,
    )


# ---------------------------------------------------------------------------
# Research Chat (RAG)
# ---------------------------------------------------------------------------
@router.post("/chat", response_model=ChatResponse)
async def research_chat(req: ChatRequest):
    """
    Conversational RAG endpoint.  Embeds the query, retrieves relevant
    vectors from Qdrant, and generates a grounded response with citations.
    """
    ticker = req.ticker.strip().upper()
    query = req.query.strip()
    logger.info(f"POST /api/agents/chat  ticker={ticker}  query='{query[:60]}…'")

    # Ensure the vector store has fresh data for this ticker
    news_intel_agent.analyze_event(ticker)

    response = research_agent.ask(ticker, query)
    return ChatResponse(ticker=ticker, query=query, response=response)


# ---------------------------------------------------------------------------
# Agent Status
# ---------------------------------------------------------------------------
@router.get("/status")
async def get_agent_status():
    """Return the current operational status of all agents."""
    from backend.llm.groq_client import groq_client
    from backend.llm.gemini_client import gemini_client
    from backend.storage.qdrant_client import qdrant_manager
    from backend.storage.redis_client import redis_client

    return {
        "agents": [
            {"name": "Market Monitor", "status": "ready", "type": "autonomous"},
            {"name": "News Intelligence", "status": "ready", "type": "triggered"},
            {"name": "Sentiment Agent", "status": "ready", "type": "triggered"},
            {"name": "Bull Agent", "status": "ready", "type": "triggered"},
            {"name": "Bear Agent", "status": "ready", "type": "triggered"},
            {"name": "Judge Agent", "status": "ready", "type": "triggered"},
            {"name": "Research Agent", "status": "ready", "type": "user-facing"},
        ],
        "llm": {
            "groq": "simulation" if groq_client.is_mock else "live",
            "gemini": "simulation" if gemini_client.is_mock else "live",
        },
        "storage": {
            "vectors": "in-memory" if qdrant_manager.is_mock else "qdrant",
            "cache": "in-memory" if redis_client.is_mock else "redis",
        },
    }


# ---------------------------------------------------------------------------
# Internal helper: persist debate alert to DB
# ---------------------------------------------------------------------------
def _persist_alert(ticker, news, bull, bear, verdict, sentiment):
    """Store completed debate results in the alerts table."""
    try:
        from backend.storage.postgres import db_manager, Alert
        session = db_manager.SessionLocal()
        alert = Alert(
            ticker=ticker,
            trigger_type="debate_pipeline",
            priority=verdict.get("recommended_action", "watch"),
            primary_driver=news.get("summary", ""),
            z_score=None,
            news_summary=news,
            bull_thesis=bull,
            bear_thesis=bear,
            verdict=verdict,
            risk_flags=None,
            sources=None,
        )
        session.add(alert)
        session.commit()
        session.close()
        logger.info(f"Alert for {ticker} persisted to database.")
    except Exception as e:
        logger.error(f"Failed to persist alert: {e}")
