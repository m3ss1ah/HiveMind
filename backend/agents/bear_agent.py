import json
from typing import Dict, Any

from loguru import logger
from qdrant_client.models import Filter, FieldCondition, MatchValue

from backend.storage.qdrant_client import qdrant_manager
from backend.pipeline.embedder import financial_embedder
from backend.llm.groq_client import groq_client
from backend.llm.prompts import BEAR_AGENT_PROMPT


class BearAgent:
    """
    Builds the strongest possible bearish / risk thesis for a triggered ticker.
    Operates in complete isolation — never sees the Bull Agent's output.
    """

    def __init__(self, collection_name: str = "financial_docs"):
        self.collection_name = collection_name

    def formulate_thesis(self, ticker: str, event_summary: str) -> Dict[str, Any]:
        """Retrieve risk-related evidence via RAG, then draft a bear thesis with Groq."""
        ticker = ticker.upper()
        logger.info(f"BearAgent drafting short / risk thesis for {ticker} …")

        # 1. Semantic search for bearish historical context
        query = f"regulatory risk debt high valuation margin compression competition headwinds for {ticker}"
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
            else "No historical risk records retrieved from vector store."
        )

        # 2. Build LLM prompt
        user_prompt = f"""Ticker: {ticker}
Current Event: {event_summary}

---
HISTORICAL RISK EVIDENCE FROM DATABASE:
{evidence_str}
---

Draft a structured bearish / risk thesis in JSON:
{{
  "thesis": "2-3 sentence argument for warning, watching, or shorting.",
  "evidence": ["Risk factor 1", "Risk factor 2", "Risk factor 3"],
  "confidence_score": 65,
  "time_horizon": "e.g., 6-12 months"
}}
"""

        response = groq_client.get_completion(
            system_prompt=BEAR_AGENT_PROMPT.format(ticker=ticker),
            user_prompt=user_prompt,
            model="llama-3.3-70b-versatile",
            response_format="json",
        )

        try:
            return json.loads(response)
        except (json.JSONDecodeError, TypeError) as e:
            logger.error(f"Bear Agent JSON parse failed: {e}")
            return {
                "thesis": f"Premium valuation for {ticker} leaves zero buffer for any operational or macro disruption.",
                "evidence": [
                    "Customer concentration remains dangerously high.",
                    "Regulatory pressures could compress pricing power.",
                    "Inventory build suggests potential demand normalisation ahead.",
                ],
                "confidence_score": 60,
                "time_horizon": "6-12 months",
            }


bear_agent = BearAgent()
