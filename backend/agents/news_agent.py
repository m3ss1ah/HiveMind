import json
from typing import Dict, Any

from loguru import logger

from backend.pipeline.ingestor import data_ingestor
from backend.pipeline.chunker import financial_chunker
from backend.pipeline.embedder import financial_embedder
from backend.storage.qdrant_client import qdrant_manager
from backend.storage.redis_client import redis_client
from backend.llm.groq_client import groq_client
from backend.llm.prompts import NEWS_INTEL_PROMPT

# Cache TTL — avoid re-analysing the same ticker within 30 minutes
NEWS_CACHE_TTL = 1800


class NewsIntelligenceAgent:
    """
    Triggered when the Market Monitor detects an anomaly.
    Fetches breaking news, embeds it into the vector store, and
    generates a consolidated event intelligence summary.
    """

    def __init__(self, collection_name: str = "financial_docs"):
        self.collection_name = collection_name
        # Idempotent — only creates if it doesn't exist (no data wipe)
        qdrant_manager.ensure_collection(self.collection_name)

    def analyze_event(self, ticker: str) -> Dict[str, Any]:
        """
        Run the full news intelligence pipeline for *ticker*.
        Results are cached in Redis for NEWS_CACHE_TTL seconds.
        """
        ticker = ticker.upper()
        cache_key = f"news_intel:{ticker}"

        # Check cache first
        cached = redis_client.get(cache_key)
        if cached:
            try:
                logger.info(f"News cache hit for {ticker}.")
                return json.loads(cached)
            except json.JSONDecodeError:
                pass

        logger.info(f"NewsIntelligenceAgent analysing {ticker} …")

        # 1. Ingest fresh articles
        articles = data_ingestor.get_ticker_news(ticker, limit=8)
        if not articles:
            logger.warning(f"No articles found for {ticker}.")
            fallback = {
                "summary": "No breaking articles available for this ticker.",
                "event_type": "unknown",
                "affected_tickers": [ticker],
                "severity_score": 1,
            }
            return fallback

        # 2. Chunk, embed, upsert into Qdrant
        points = financial_chunker.prepare_rag_points(
            ticker=ticker,
            articles=articles,
            embedder_func=financial_embedder.embed_text,
        )
        qdrant_manager.upsert(self.collection_name, points)
        logger.info(f"Ingested {len(points)} RAG points for {ticker}.")

        # 3. Build headline context for the LLM
        headlines = "\n".join(
            f"- {a.get('title', 'N/A')} ({a.get('publisher', 'Unknown')})"
            for a in articles
        )

        user_prompt = f"""Ticker: {ticker}
Breaking News Headlines:
{headlines}

Generate a consolidated event intelligence report in JSON format:
{{
  "summary": "What is the primary driving event?",
  "event_type": "e.g., Earnings / Regulatory / Partnership / Macro",
  "affected_tickers": ["{ticker}"],
  "severity_score": 5
}}
"""

        # 4. Summarise with fast Llama 3.1 8B
        response = groq_client.get_completion(
            system_prompt=NEWS_INTEL_PROMPT.format(ticker=ticker),
            user_prompt=user_prompt,
            model="llama-3.1-8b-instant",
            response_format="json",
        )

        try:
            result = json.loads(response)
        except (json.JSONDecodeError, TypeError) as e:
            logger.error(f"Failed to parse news JSON: {e}. Using fallback.")
            result = {
                "summary": "Mixed signals observed across recent headlines.",
                "event_type": "Mixed",
                "affected_tickers": [ticker],
                "severity_score": 5,
            }

        # 5. Cache the result
        redis_client.set(cache_key, json.dumps(result), ex=NEWS_CACHE_TTL)
        return result


news_intel_agent = NewsIntelligenceAgent()
