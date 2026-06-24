import json
import time
from typing import List, Dict, Any
from loguru import logger
from backend.pipeline.ingestor import data_ingestor
from backend.pipeline.anomaly import anomaly_detector
from backend.storage.redis_client import redis_client

class MarketMonitorAgent:
    def __init__(self, tickers: List[str]):
        self.tickers = [t.upper() for t in tickers]
        # Keep internal sliding price/volume registers for z-score calculations
        self._price_history: Dict[str, List[float]] = {}
        self._volume_history: Dict[str, List[float]] = {}

    def initialize_history(self):
        """
        Populates registers with 20 days of historical data from yfinance.
        """
        logger.info("Initializing historical data registers for Market Monitor...")
        for ticker in self.tickers:
            candles = data_ingestor.get_historical_prices(ticker, period="1mo")
            if not candles:
                continue
                
            # Log the pricing records
            prices = []
            volumes = []
            
            # Calculate day-to-day percentage changes for baseline z-score
            for i in range(1, len(candles)):
                prev = candles[i-1]["close"]
                curr = candles[i]["close"]
                change = ((curr - prev) / prev) * 100.0
                prices.append(change)
                volumes.append(float(candles[i]["volume"]))

            self._price_history[ticker] = prices
            self._volume_history[ticker] = volumes
            logger.info(f"Loaded {len(prices)} baseline registers for {ticker}.")

    def check_market(self) -> List[Dict[str, Any]]:
        """
        Polls the latest pricing point for each ticker and executes z-score logic.
        """
        triggered_events = []
        
        for ticker in self.tickers:
            logger.info(f"Checking live feed for {ticker}...")
            # Fetch latest 2-day hourly quotes or daily candles to get the current candle
            candles = data_ingestor.get_historical_prices(ticker, period="5d")
            if len(candles) < 2:
                logger.warning(f"Insufficient quote data to scan {ticker}.")
                continue
                
            # Compute current price change & volume
            last_candle = candles[-1]
            prev_candle = candles[-2]
            
            curr_pct_change = ((last_candle["close"] - prev_candle["close"]) / prev_candle["close"]) * 100.0
            curr_volume = float(last_candle["volume"])

            # Fetch historical registers
            hist_prices = self._price_history.get(ticker, [])
            hist_volumes = self._volume_history.get(ticker, [])

            # Run evaluation
            analysis = anomaly_detector.evaluate_market_data(
                current_price_change=curr_pct_change,
                historical_price_changes=hist_prices,
                current_volume=curr_volume,
                historical_volumes=hist_volumes
            )

            if analysis["triggered"]:
                event_payload = {
                    "ticker": ticker,
                    "event_type": analysis["trigger_type"],
                    "priority": analysis["priority"],
                    "price_change": round(curr_pct_change, 2),
                    "price_z": analysis["price"]["z_score"],
                    "volume_z": analysis["volume"]["z_score"],
                    "timestamp": time.time()
                }
                
                # Publish event to Redis
                redis_client.publish(
                    channel="market_triggers",
                    message=json.dumps(event_payload)
                )
                logger.info(f"!!! TRIGGER FIRED FOR {ticker} !!! Published alert event.")
                triggered_events.append(event_payload)
                
            # Update rolling historical sliding register with latest values
            if ticker in self._price_history:
                self._price_history[ticker].append(curr_pct_change)
                self._price_history[ticker] = self._price_history[ticker][-20:] # Keep rolling 20 window
            if ticker in self._volume_history:
                self._volume_history[ticker].append(curr_volume)
                self._volume_history[ticker] = self._volume_history[ticker][-20:]

        return triggered_events
