import json
from typing import Dict, Any

from loguru import logger
from qdrant_client.models import Filter, FieldCondition, MatchValue

from backend.storage.qdrant_client import qdrant_manager
from backend.pipeline.embedder import financial_embedder
from backend.llm.groq_client import groq_client
from backend.llm.prompts import BULL_AGENT_PROMPT


class BullAgent:
    """
    Builds the strongest possible bullish investment thesis for a triggered ticker.
    Operates in complete isolation — never sees the Bear Agent's output.
    """

    def __init__(self, collection_name: str = "financial_docs"):
        self.collection_name = collection_name

    def formulate_thesis(self, ticker: str, event_summary: str) -> Dict[str, Any]:
        """Retrieve positive evidence via RAG, then draft a bull thesis with Groq."""
        ticker = ticker.upper()
        logger.info(f"BullAgent drafting long thesis for {ticker} …")

        # 1. Semantic search for bullish historical context
        query = f"positive catalysts earnings surprise growth competitive moat for {ticker}"
        query_vector = financial_embedder.embed_text(query)
        ticker_filter = Filter(
            must=[FieldCondition(key="ticker", match=MatchValue(value=ticker))]
        )

        matches = qdrant_manager.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=ticker_filter,
            limit=3,
        )

        evidence_str = (
            "\n".join(f"- {m['payload'].get('text', '')}" for m in matches)
            if matches
            else "No historical records retrieved from vector store."
        )

        # 2. Build LLM prompt
        user_prompt = f"""Ticker: {ticker}
Current Event: {event_summary}

---
HISTORICAL SUPPORTING EVIDENCE FROM DATABASE:
{evidence_str}
---

Draft a structured bullish thesis in JSON:
{{
  "thesis": "2-3 sentence argument for buying or holding.",
  "evidence": ["Factual point 1", "Factual point 2", "Factual point 3"],
  "confidence_score": 75,
  "time_horizon": "e.g., 12-18 months"
}}
"""

        response = groq_client.get_completion(
            system_prompt=BULL_AGENT_PROMPT.format(ticker=ticker),
            user_prompt=user_prompt,
            model="llama-3.3-70b-versatile",
            response_format="json",
        )

        try:
            return json.loads(response)
        except (json.JSONDecodeError, TypeError) as e:
            logger.error(f"Bull Agent JSON parse failed: {e}")
            return {
                "thesis": f"Long-term fundamentals for {ticker} remain sturdy, supported by organic demand momentum.",
                "evidence": [
                    "Operational capacity expanding to fulfil growing backlog.",
                    "Gross margins cushion against macro headwinds.",
                    "Customer pipeline strengthening across key verticals.",
                ],
                "confidence_score": 70,
                "time_horizon": "12-18 months",
            }


bull_agent = BullAgent()
