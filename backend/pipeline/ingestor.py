import requests
from typing import List, Dict, Any

import yfinance as yf
from loguru import logger

from backend.config import settings


class DataIngestor:
    """Fetches price history and news from free financial data APIs."""

    def __init__(self):
        self.news_key = settings.NEWSAPI_KEY
        self.massive_key = settings.MASSIVE_KEY

    # ------------------------------------------------------------------
    # Prices (yfinance — unlimited, no key needed)
    # ------------------------------------------------------------------
    def get_historical_prices(
        self, ticker: str, period: str = "1mo", interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        """
        Return a list of candles: [{date, open, high, low, close, volume}].
        yfinance is entirely free with no rate limits.
        """
        logger.info(f"Fetching prices for {ticker}  period={period}  interval={interval}")
        try:
            df = yf.Ticker(ticker).history(period=period, interval=interval)
            if df.empty:
                logger.warning(f"No price data returned for {ticker}.")
                return []

            df = df.reset_index()
            # Normalise the date column (can be 'Date' or 'Datetime' depending on interval)
            date_col = "Datetime" if "Datetime" in df.columns else "Date"
            df[date_col] = df[date_col].dt.strftime("%Y-%m-%d")

            return [
                {
                    "date": row[date_col],
                    "open": round(float(row["Open"]), 4),
                    "high": round(float(row["High"]), 4),
                    "low": round(float(row["Low"]), 4),
                    "close": round(float(row["Close"]), 4),
                    "volume": int(row["Volume"]),
                }
                for _, row in df.iterrows()
            ]
        except Exception as e:
            logger.error(f"yfinance fetch failed for {ticker}: {e}")
            return []

    # ------------------------------------------------------------------
    # News (yfinance + optional NewsAPI)
    # ------------------------------------------------------------------
    def get_ticker_news(self, ticker: str, limit: int = 8) -> List[Dict[str, Any]]:
        """
        Combine news from yfinance (always free) and NewsAPI (free tier, if key set).
        """
        articles: List[Dict[str, Any]] = []

        # 1. yfinance news (format changed in recent versions)
        try:
            stock = yf.Ticker(ticker)
            raw_news = stock.news or []
            for item in raw_news[:limit]:
                # yfinance >=0.2.36 wraps news differently
                content = item.get("content") or item
                articles.append({
                    "title": content.get("title") or item.get("title", ""),
                    "publisher": (
                        content.get("provider", {}).get("displayName")
                        or item.get("publisher", "Yahoo Finance")
                    ),
                    "link": content.get("canonicalUrl", {}).get("url") or item.get("link", ""),
                    "published_at": content.get("pubDate") or str(item.get("providerPublishTime", "")),
                    "summary": content.get("summary") or item.get("summary", ""),
                    "source": "Yahoo Finance",
                })
        except Exception as e:
            logger.warning(f"yfinance news failed for {ticker}: {e}")

        # 2. NewsAPI (only if a real key is configured)
        if not settings.is_placeholder("NEWSAPI_KEY"):
            try:
                url = (
                    f"https://newsapi.org/v2/everything"
                    f"?q={ticker}&sortBy=publishedAt&pageSize={limit}"
                    f"&apiKey={self.news_key}"
                )
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200:
                    for item in resp.json().get("articles", []):
                        articles.append({
                            "title": item.get("title", ""),
                            "publisher": item.get("source", {}).get("name", "Unknown"),
                            "link": item.get("url", ""),
                            "published_at": item.get("publishedAt", ""),
                            "summary": item.get("description", ""),
                            "source": "NewsAPI",
                        })
                else:
                    logger.warning(f"NewsAPI {resp.status_code}: {resp.text[:200]}")
            except Exception as e:
                logger.error(f"NewsAPI request failed: {e}")
        else:
            logger.debug("NewsAPI key is placeholder — skipping.")

        logger.info(f"Collected {len(articles)} articles for {ticker}.")
        return articles[:limit]


data_ingestor = DataIngestor()
