from typing import Dict, Any

from loguru import logger
from qdrant_client.models import Filter, FieldCondition, MatchValue

from backend.storage.qdrant_client import qdrant_manager
from backend.pipeline.embedder import financial_embedder
from backend.llm.groq_client import groq_client
from backend.llm.prompts import RESEARCH_AGENT_PROMPT


class ResearchAgent:
    """
    User-facing conversational agent.  Answers questions about a ticker
    using grounded, cited evidence from the Qdrant vector store (RAG).
    """

    def __init__(self, collection_name: str = "financial_docs"):
        self.collection_name = collection_name

    def ask(self, ticker: str, query: str) -> str:
        """
        RAG pipeline:
        1. Embed the user query.
        2. Filtered similarity search in Qdrant.
        3. Build a grounded prompt with inline citations.
        4. Generate response via Groq Llama 3.1 70B.
        """
        ticker = ticker.upper()
        logger.info(f"ResearchAgent query for {ticker}: '{query}'")

        # 1. Embed
        query_vector = financial_embedder.embed_text(query)

        # 2. Filtered search
        ticker_filter = Filter(
            must=[FieldCondition(key="ticker", match=MatchValue(value=ticker))]
        )
        matches = qdrant_manager.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=ticker_filter,
            limit=5,
        )

        # 3. Build context blocks with citations
        if not matches:
            logger.warning(f"No vectors found for {ticker}. LLM will rely on general knowledge.")
            context_str = "No specific documents retrieved for this ticker from the vector database."
        else:
            blocks = []
            for idx, m in enumerate(matches, 1):
                p = m.get("payload", {})
                citation = f"[Source: {p.get('publisher','Unknown')}, {p.get('published_at','?')}]"
                blocks.append(f"Document [{idx}] {citation}:\n{p.get('text','')}\n")
            context_str = "\n".join(blocks)

        # 4. Prompt
        user_prompt = f"""Ticker: {ticker}
User Question: {query}

---
RETRIEVED FINANCIAL CONTEXT:
{context_str}
---

Synthesise a professional, grounded response. Cite sources inline using
the format [Source: Publisher, Date]. If the context is insufficient,
state that clearly rather than speculating.
"""

        return groq_client.get_completion(
            system_prompt=RESEARCH_AGENT_PROMPT,
            user_prompt=user_prompt,
            model="llama-3.3-70b-versatile",
        )


research_agent = ResearchAgent()
