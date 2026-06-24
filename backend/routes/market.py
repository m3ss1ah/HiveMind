"""
/api/market — Price quotes, historical candles, and anomaly scanning.
"""
import time

from fastapi import APIRouter, HTTPException, Query
from loguru import logger

from backend.pipeline.ingestor import data_ingestor
from backend.pipeline.anomaly import anomaly_detector
from backend.schemas import QuoteResponse, MonitorScanResponse

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/quote/{ticker}", response_model=QuoteResponse)
async def get_quote(ticker: str, period: str = Query("1mo", description="yfinance period")):
    """
    Fetch historical candles for a ticker and return the latest quote plus
    full candle array for charting.
    """
    ticker = ticker.strip().upper()
    logger.info(f"GET /api/market/quote/{ticker}  period={period}")

    candles = data_ingestor.get_historical_prices(ticker, period=period)
    if not candles:
        raise HTTPException(status_code=404, detail=f"No price data for {ticker}.")

    last = candles[-1]
    prev = candles[-2] if len(candles) >= 2 else candles[-1]
    change_pct = round(((last["close"] - prev["close"]) / prev["close"]) * 100, 2) if prev["close"] else 0.0

    return QuoteResponse(
        ticker=ticker,
        price=last["close"],
        change_pct=change_pct,
        volume=last["volume"],
        high=last["high"],
        low=last["low"],
        prev_close=prev["close"],
        candles=candles,
    )


@router.get("/anomaly/{ticker}")
async def check_anomaly(ticker: str, period: str = Query("1mo", description="Baseline period")):
    """
    Run a single-ticker anomaly check and return the z-score evaluation.
    Does NOT trigger the agent pipeline — use /api/debate/trigger for that.
    """
    ticker = ticker.strip().upper()
    logger.info(f"GET /api/market/anomaly/{ticker}")

    candles = data_ingestor.get_historical_prices(ticker, period=period)
    if len(candles) < 5:
        raise HTTPException(status_code=400, detail=f"Not enough history for {ticker} to compute z-scores.")

    # Build baselines
    price_changes = []
    volumes = []
    for i in range(1, len(candles)):
        prev_c = candles[i - 1]["close"]
        curr_c = candles[i]["close"]
        if prev_c:
            price_changes.append(((curr_c - prev_c) / prev_c) * 100.0)
        volumes.append(float(candles[i]["volume"]))

    current_pct = price_changes[-1] if price_changes else 0.0
    current_vol = volumes[-1] if volumes else 0.0

    result = anomaly_detector.evaluate_market_data(
        current_price_change=current_pct,
        historical_price_changes=price_changes[:-1],
        current_volume=current_vol,
        historical_volumes=volumes[:-1],
    )

    return {
        "ticker": ticker,
        "timestamp": time.time(),
        **result,
    }


@router.post("/scan", response_model=MonitorScanResponse)
async def scan_market(tickers: list[str] | None = None):
    """
    Scan multiple tickers for anomalies.  Defaults to tracked tickers
    from .env if none are provided.
    """
    from backend.config import settings
    from backend.agents.market_monitor import MarketMonitorAgent

    scan_tickers = tickers or settings.tracked_tickers_list
    logger.info(f"POST /api/market/scan  tickers={scan_tickers}")

    monitor = MarketMonitorAgent(scan_tickers)
    monitor.initialize_history()
    triggered = monitor.check_market()

    return MonitorScanResponse(
        scanned=scan_tickers,
        triggered=triggered,
        total_triggers=len(triggered),
    )
