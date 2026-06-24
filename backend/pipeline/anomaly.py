import numpy as np
from typing import List, Tuple, Dict, Any
from loguru import logger

class AnomalyDetector:
    @staticmethod
    def calculate_z_score(current_value: float, historical_values: List[float]) -> Tuple[bool, float]:
        """
        Calculates the z-score of a current value relative to historical data.
        Returns (is_anomaly, z_score).
        """
        if not historical_values or len(historical_values) < 3:
            # Not enough history to reliably detect anomalies
            return False, 0.0

        mean = float(np.mean(historical_values))
        std = float(np.std(historical_values))

        if std == 0.0:
            return False, 0.0

        z_score = (current_value - mean) / std
        # Standard threshold of 2.5 standard deviations
        is_anomaly = abs(z_score) > 2.5
        return is_anomaly, round(z_score, 2)

    @classmethod
    def evaluate_market_data(
        cls, 
        current_price_change: float, 
        historical_price_changes: List[float],
        current_volume: float, 
        historical_volumes: List[float]
    ) -> Dict[str, Any]:
        """
        Runs z-score anomaly checks on both price changes and volumes, returns alert classifications.
        """
        price_anomaly, price_z = cls.calculate_z_score(current_price_change, historical_price_changes)
        volume_anomaly, volume_z = cls.calculate_z_score(current_volume, historical_volumes)

        # Trigger logic
        triggered = price_anomaly or volume_anomaly
        priority = "Low"
        trigger_type = "no_event"

        if price_anomaly and volume_anomaly:
            priority = "Very High"
            trigger_type = "price_volume_spike"
        elif price_anomaly:
            priority = "High"
            trigger_type = "price_deviation"
        elif volume_anomaly:
            priority = "High"
            trigger_type = "volume_surge"

        logger.info(f"Anomaly Evaluation: Price Z={price_z} | Volume Z={volume_z} | Priority={priority}")

        return {
            "triggered": triggered,
            "trigger_type": trigger_type,
            "priority": priority,
            "price": {
                "is_anomaly": price_anomaly,
                "z_score": price_z,
                "current": current_price_change
            },
            "volume": {
                "is_anomaly": volume_anomaly,
                "z_score": volume_z,
                "current": current_volume
            }
        }

anomaly_detector = AnomalyDetector()
