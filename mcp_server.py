import time
import json
import yaml
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from prometheus_collector import PrometheusCollector
from grafana_collector import GrafanaCollector
from anomaly_detector import AnomalyDetector
from prioritization_engine import PrioritizationEngine
from gemini_analyzer import GeminiAnalyzer
import logging
from logging.handlers import RotatingFileHandler
import os
from datetime import datetime
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from alert_system import alert

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler('mcp_server.log', maxBytes=5*1024*1024, backupCount=3),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class MCPServerConfig:
    prometheus_url: str
    grafana_url: str
    grafana_api_key: str
    gemini_api_key: str
    collection_interval: int = 300
    evaluation_interval: int = 60
    max_workers: int = 5
    enable_prometheus: bool = True
    enable_grafana: bool = False

class MCPServer:

    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.prometheus = PrometheusCollector(config.prometheus_url)
        self.grafana = GrafanaCollector(config.grafana_url, config.grafana_api_key)
        self.anomaly_detector = AnomalyDetector(config.gemini_api_key)
        self.prioritization_engine = PrioritizationEngine(config.gemini_api_key)
        self.gemini_analyzer = GeminiAnalyzer(config.gemini_api_key)
        self.executor = ThreadPoolExecutor(max_workers=config.max_workers)
        self.running = False
        self.log_dir = "mcp_logs"
        self._ensure_log_directory()
        self.mongo_client = None
        self._init_mongodb()

        self.latest_gemini_analysis = None  # Store last Gemini analysis result

    def _init_mongodb(self):
        try:
            self.mongo_client = MongoClient(
                "mongodb+srv://shanthanug00:mcpmcp@cluster0.79zutsw.mongodb.net/"
            )
            logger.info("Connected to MongoDB Atlas")
        except PyMongoError as e:
            logger.error(f"Failed to connect to MongoDB: {e}")

    def _save_to_mongodb(self, data: Any, db_name: str, collection_name: str) -> bool:
        if not self.mongo_client:
            return False

        try:
            db = self.mongo_client.get_database(db_name)
            collection = db[collection_name]
            result = collection.insert_one(self._serialize_for_json(data))
            print(f"[✓] Uploaded {len(data) if hasattr(data, '__len__') else 'unknown'} items to MongoDB collection '{collection_name}' in database '{db_name}'.")
            return result.acknowledged
        except PyMongoError as e:
            logger.error(f"Failed to save to MongoDB: {e}")
            return False

    def _ensure_log_directory(self):
        os.makedirs(self.log_dir, exist_ok=True)

    def _serialize_for_json(self, data):
        if isinstance(data, dict):
            return {k: self._serialize_for_json(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._serialize_for_json(item) for item in data]
        elif hasattr(data, 'to_dict') and callable(data.to_dict):
            return self._serialize_for_json(data.to_dict())
        else:
            return data

    def _save_to_json_file(self, data: Any, prefix: str) -> Optional[str]:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}.json"
        filepath = os.path.join(self.log_dir, filename)

        try:
            serialized = self._serialize_for_json(data)
            with open(filepath, 'w') as f:
                json.dump(serialized, f, indent=2)
            logger.info(f"Saved {prefix} data to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save {prefix} data: {e}")
            return None

    def run_cycle(self) -> Optional[Dict[str, Any]]:
        cycle_start = datetime.now()
        logger.info(f"Starting monitoring cycle at {cycle_start}")

        try:
            metrics = self._collect_metrics()
            metric_count = len(metrics)
            metrics_path = self._save_to_json_file(metrics, "metrics")
            logger.info(f"Collected {metric_count} metrics")

            analysis_result = self.analyze_metrics_with_gemini(metrics)
            self.latest_gemini_analysis = analysis_result  # Store latest analysis result

            logger.info(f"Gemini analysis result: {analysis_result}\nReason: {analysis_result.get('explanation')}")

            anomaly_count = 0
            prioritized_count = 0
            anomalies_path = None
            prioritized_path = None

            if analysis_result.get("run_anomaly_detection", False):
                anomalies = self._detect_anomalies(metrics)
                anomaly_count = len(anomalies.get("error_logs", []))
                anomalies_path = self._save_to_json_file(anomalies, "anomalies")
                if anomalies:
                    self._save_to_mongodb(anomalies, "mcp", "anomalies")
                logger.info(f"Detected {anomaly_count} anomalies")

                prioritized = self._prioritize_anomalies(anomalies)
                print(f"Prioritized: {prioritized}")
                if analysis_result.get("notify_slack", True):
                    alert(prioritized)
                prioritized_count = len(prioritized)
                prioritized_path = self._save_to_json_file(prioritized, "prioritized_anomalies")
                logger.info(f"Prioritized {prioritized_count} anomalies")

                self._take_actions(prioritized)
            else:
                logger.info(f"Gemini decided to skip anomaly detection for this cycle. {analysis_result.get('explanation')}")

            cycle_duration = datetime.now() - cycle_start
            logger.info(f"Completed monitoring cycle in {cycle_duration.total_seconds():.2f} seconds")

            return {
                "metrics_collected": metric_count,
                "anomalies_detected": anomaly_count,
                "anomalies_prioritized": prioritized_count,
                "metrics_path": metrics_path,
                "anomalies_path": anomalies_path,
                "prioritized_path": prioritized_path,
                "cycle_duration_seconds": cycle_duration.total_seconds(),
                "timestamp": cycle_start.isoformat(),
                "gemini_analysis": analysis_result
            }

        except Exception as e:
            logger.error(f"Monitoring cycle failed: {e}", exc_info=True)
        return None

    def _collect_metrics(self) -> Dict[str, Any]:
        metrics = {}
        futures = []

        with ThreadPoolExecutor(max_workers=2) as executor:
            if self.config.enable_prometheus:
                futures.append(executor.submit(self.prometheus.collect_metrics,
                                               self.prometheus.get_valuable_metrics()))
            if self.config.enable_grafana:
                futures.append(executor.submit(self.grafana.collect_dashboard_data))

            for future in as_completed(futures):
                try:
                    result = future.result()
                    if isinstance(result, dict):
                        for key, value in result.items():
                            metrics[key] = value.to_dict() if hasattr(value, "to_dict") else value
                except Exception as e:
                    logger.error(f"Error during metric collection: {e}")

        return metrics

    def analyze_metrics_with_gemini(self, metrics: Dict[str, Any]) -> Dict[str, bool]:
        try:
            return self.gemini_analyzer.decide_tools(metrics)
        except Exception as e:
            logger.error(f"Gemini analysis failed: {e}")
            return {
                "run_anomaly_detection": True,
                "run_other_tools": False,
                "explanation": "Defaulted to run anomaly detection due to error."
            }

    def _detect_anomalies(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        if not metrics:
            logger.warning("No metrics collected for anomaly detection")
            return {"error_logs": []}

        try:
            return self.anomaly_detector.detect_anomalies(metrics)
        except Exception as e:
            logger.error(f"Error during anomaly detection: {e}")
            return {"error_logs": []}

    def _prioritize_anomalies(self, anomalies: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not anomalies.get("error_logs"):
            logger.info("No anomalies to prioritize")
            return []

        try:
            return self.prioritization_engine.prioritize([
                a.to_dict() if hasattr(a, 'to_dict') else a for a in anomalies["error_logs"]
            ])
        except Exception as e:
            logger.error(f"Error during prioritization: {e}")
            return []
        
    def query_metric(self, query: str, time_range: str = "1h") -> Dict[str, Any]:
        """
        Query a specific Prometheus metric with custom time range.
        
        Args:
            query: The PromQL query to execute
            time_range: Time range string (e.g., "1h", "30m", "2d")
            
        Returns:
            Dictionary containing metric data and metadata
        """
        if not self.config.enable_prometheus:
            return {
                "error": "Prometheus collection is disabled in config",
                "query": query,
                "time_range": time_range
            }
        
        try:
            result = self.prometheus.query_metric(query, time_range)
            
            # Save the query result to JSON file
            self._save_to_json_file(result, "metric_query")
            
            return result
        except Exception as e:
            logger.error(f"Error querying metric {query}: {e}")
            return {
                "error": str(e),
                "query": query,
                "time_range": time_range
            }

    def _take_actions(self, prioritized_anomalies: List[Any]) -> None:
        if not prioritized_anomalies:
            logger.info("No actions to take")
            return

        logger.info(f"Processing {len(prioritized_anomalies)} prioritized anomalies")

        for anomaly in prioritized_anomalies:
            try:
                if isinstance(anomaly, dict):
                    priority_rank = anomaly.get('priority_rank', 'N/A')
                    mitigation = anomaly.get('mitigation', 'No mitigation info')
                else:
                    priority_rank = getattr(anomaly, 'priority_rank', 'N/A')
                    mitigation = getattr(anomaly, 'mitigation', 'No mitigation info')

                logger.info(f"Action for priority {priority_rank}: {mitigation}")
            except Exception as e:
                logger.error(f"Error processing anomaly action: {e}")

    def start(self) -> None:
        if self.running:
            logger.warning("Server is already running")
            return

        self.running = True
        logger.info("MCP Server started")

        try:
            while self.running:
                start_time = time.time()
                self.run_cycle()
                sleep_time = max(0, self.config.collection_interval - (time.time() - start_time))
                if sleep_time > 0:
                    time.sleep(sleep_time)
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        finally:
            self.running = False
            logger.info("MCP Server stopped")

    def stop(self) -> None:
        self.running = False
        logger.info("Stopping MCP Server")

    def get_latest_gemini_analysis(self) -> Optional[Dict[str, Any]]:
        """
        Return the last Gemini analysis result or None if no analysis done yet.
        """
        return self.latest_gemini_analysis

def load_config(config_path: str = "config.yaml") -> MCPServerConfig:
    try:
        with open(config_path) as f:
            config_data = yaml.safe_load(f)
            return MCPServerConfig(**config_data)
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        raise

if __name__ == "__main__":
    try:
        config = load_config()
        server = MCPServer(config)
        server.start()
    except Exception as e:
        logger.error(f"Failed to start MCP Server: {e}")