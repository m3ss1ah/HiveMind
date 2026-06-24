import uuid
from typing import List, Dict, Any, Callable

from loguru import logger


class FinancialChunker:
    """
    Splits financial text into overlapping chunks suitable for embedding.

    Default sizes are aligned with the project spec:
      - News / general text : ~400 tokens ≈ 1 600 chars, 200-char overlap
      - Dense filings (10-K) : ~600 tokens ≈ 2 400 chars, 300-char overlap
    """

    @staticmethod
    def chunk_text(
        text: str,
        chunk_size: int = 1600,
        chunk_overlap: int = 200,
    ) -> List[str]:
        """Return overlapping character-level chunks from *text*."""
        if not text or not text.strip():
            return []

        chunks: List[str] = []
        start = 0
        length = len(text)

        while start < length:
            end = min(start + chunk_size, length)
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            # Advance by (chunk_size - overlap) but at least 1 char to avoid infinite loop
            start += max(chunk_size - chunk_overlap, 1)

        return chunks

    @staticmethod
    def prepare_rag_points(
        ticker: str,
        articles: List[Dict[str, Any]],
        embedder_func: Callable[[str], List[float]],
    ) -> List[Dict[str, Any]]:
        """
        Convert raw news articles into Qdrant-ready point dicts:
        ``[{"id": ..., "vector": [...], "payload": {...}}]``
        """
        points: List[Dict[str, Any]] = []

        for art in articles:
            title = art.get("title") or ""
            summary = art.get("summary") or ""
            full_text = f"Title: {title}\nSummary: {summary}".strip()

            if not full_text:
                continue

            chunks = FinancialChunker.chunk_text(full_text)

            for chunk_idx, chunk in enumerate(chunks):
                vector = embedder_func(chunk)
                points.append({
                    "id": str(uuid.uuid4()),
                    "vector": vector,
                    "payload": {
                        "ticker": ticker.upper(),
                        "title": title,
                        "publisher": art.get("publisher", "Unknown"),
                        "link": art.get("link", ""),
                        "published_at": str(art.get("published_at", "")),
                        "source": art.get("source", "Unknown"),
                        "doc_type": "news",
                        "chunk_index": chunk_idx,
                        "text": chunk,
                    },
                })

        logger.info(f"Chunked {len(articles)} articles → {len(points)} vector points for {ticker}.")
        return points


financial_chunker = FinancialChunker()
