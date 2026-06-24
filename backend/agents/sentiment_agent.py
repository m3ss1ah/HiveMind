import time
from typing import Dict, Any, List

from loguru import logger


class SentimentAgent:
    """
    Analyses social-media sentiment for a ticker using simulated FinBERT scoring.
    Tracks both point-in-time sentiment and velocity (rate of change).

    NOTE: In production, replace fetch_reddit_posts() with PRAW integration
    and the keyword scorer with a real FinBERT HuggingFace pipeline.
    """

    def __init__(self):
        # Rolling vault: ticker → [{timestamp, score}]
        self._vault: Dict[str, List[Dict[str, float]]] = {}

    # ------------------------------------------------------------------
    # Data fetching (simulation placeholder)
    # ------------------------------------------------------------------
    @staticmethod
    def fetch_reddit_posts(ticker: str) -> List[Dict[str, str]]:
        """
        Simulates scraping r/wallstreetbets, r/investing, and StockTwits.
        Replace with PRAW or StockTwits API in production.
        """
        logger.info(f"Scanning social feeds for ${ticker} …")
        return [
            {"text": f"Insane growth prospects for ${ticker}, loading up on calls!", "subreddit": "wallstreetbets"},
            {"text": f"Honestly, ${ticker} valuation is stretched. High debt load is scary.", "subreddit": "investing"},
            {"text": f"Wait and see on ${ticker} earnings next week — could go either way.", "subreddit": "stocks"},
            {"text": f"${ticker} just broke out of a 3-month channel. Momentum is real.", "subreddit": "wallstreetbets"},
            {"text": f"Revenue growth decelerating for ${ticker}. Priced to perfection.", "subreddit": "investing"},
        ]

    # ------------------------------------------------------------------
    # Sentiment scoring (FinBERT simulation)
    # ------------------------------------------------------------------
    @staticmethod
    def _score_text(text: str) -> float:
        """
        Simple keyword-based scorer simulating FinBERT output (-1 … +1).
        In production this would call:
            transformers.pipeline("sentiment-analysis", model="ProsusAI/finbert")
        """
        t = text.lower()
        bullish_words = {"growth", "calls", "loading up", "broke out", "momentum", "buy", "bullish", "moon"}
        bearish_words = {"stretched", "scary", "debt", "decelerating", "overvalued", "priced to perfection", "risk"}

        bull_hits = sum(1 for w in bullish_words if w in t)
        bear_hits = sum(1 for w in bearish_words if w in t)

        if bull_hits + bear_hits == 0:
            return 0.0
        return round((bull_hits - bear_hits) / (bull_hits + bear_hits), 2)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------
    def evaluate_sentiment(self, ticker: str) -> Dict[str, Any]:
        """
        Score recent social posts and compute sentiment velocity
        (change over time, not just a single snapshot).
        """
        ticker = ticker.upper()
        posts = self.fetch_reddit_posts(ticker)

        scores = [self._score_text(p["text"]) for p in posts]
        avg_score = sum(scores) / len(scores) if scores else 0.0

        # Store rolling record
        now = time.time()
        self._vault.setdefault(ticker, []).append({"timestamp": now, "score": avg_score})

        # Trim vault to last 24 h of records
        cutoff = now - 86400
        self._vault[ticker] = [r for r in self._vault[ticker] if r["timestamp"] > cutoff]

        # Velocity: compare last-2-hour average vs 24-hour average
        two_h_ago = now - 7200
        recent = [r["score"] for r in self._vault[ticker] if r["timestamp"] > two_h_ago]
        all_day = [r["score"] for r in self._vault[ticker]]

        baseline = sum(all_day) / len(all_day) if all_day else 0.0
        current = sum(recent) / len(recent) if recent else avg_score
        velocity = round(current - baseline, 3)

        verdict = "bullish" if avg_score > 0.1 else "bearish" if avg_score < -0.1 else "neutral"

        logger.info(f"Sentiment {ticker}: score={avg_score:+.2f}  vel={velocity:+.3f}  → {verdict}")

        return {
            "score": round(avg_score, 2),
            "velocity": velocity,
            "volume_social": len(posts),
            "verdict": verdict,
        }


sentiment_agent = SentimentAgent()
