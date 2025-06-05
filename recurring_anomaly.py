from typing import List, Dict, Any
from datetime import datetime, timedelta
from pymongo import MongoClient
import logging

logger = logging.getLogger(__name__)

class RecurringAnomalyDetector:
    def __init__(self, mongo_uri: str, db_name: str = "mcp", collection_name: str = "anomalies"):
        self.client = MongoClient(mongo_uri)
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]

    def find_recurring_anomalies(self, lookback_hours: int = 24, min_occurrences: int = 2) -> List[Dict[str, Any]]:
        """
        Find anomalies that have occurred multiple times in the past and are currently active.
        
        Args:
            lookback_hours: How far back to look in anomaly timestamps
            min_occurrences: Minimum number of times anomaly must have appeared to be considered recurring
        
        Returns:
            List of dictionaries describing recurring anomalies, including counts and last seen timestamp.
        """
        now = datetime.utcnow()
        start_time = now - timedelta(hours=lookback_hours)

        # Fetch anomalies in the lookback period
        try:
            recent_anomalies_cursor = self.collection.find({
                "timestamp": {"$gte": start_time.isoformat()}
            })
            recent_anomalies = list(recent_anomalies_cursor)
        except Exception as e:
            logger.error(f"Error querying MongoDB for anomalies: {e}")
            return []

        # Group anomalies by a unique key: (target, metric, reason)
        grouped = {}
        for anomaly in recent_anomalies:
            key = (
                anomaly.get("target"),
                anomaly.get("metric"),
                anomaly.get("reason"),
            )
            if key not in grouped:
                grouped[key] = {
                    "target": anomaly.get("target"),
                    "metric": anomaly.get("metric"),
                    "reason": anomaly.get("reason"),
                    "category": anomaly.get("category", "unknown"),
                    "mitigation": anomaly.get("mitigation", "N/A"),
                    "count": 0,
                    "last_seen": anomaly.get("timestamp")
                }
            grouped[key]["count"] += 1
            # Update last_seen if newer
            if anomaly.get("timestamp") > grouped[key]["last_seen"]:
                grouped[key]["last_seen"] = anomaly.get("timestamp")

        # Filter groups that meet min_occurrences
        recurring = [
            anomaly_data for anomaly_data in grouped.values()
            if anomaly_data["count"] >= min_occurrences
        ]

        logger.info(f"Found {len(recurring)} recurring anomalies in the last {lookback_hours} hours")

        return recurring
