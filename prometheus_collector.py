import requests
import time
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import re
import logging
from llama3_request import query_llama3
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class PrometheusMetric:
    name: str
    values: List[Dict[str, Any]]
    labels: Dict[str, str]

    def to_dict(self):
        return {
            "name": self.name,
            "values": self.values,
            "labels": self.labels
        }


class PrometheusCollector:
    def __init__(self, prometheus_url: str = "http://localhost:9090", timeout: int = 10):
        self.prometheus_url = prometheus_url
        self.timeout = timeout
        self.executor = ThreadPoolExecutor(max_workers=5)
        
    def get_all_metric_names(self) -> List[str]:
        """Fetch all available metric names from Prometheus"""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/label/__name__/values",
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return data["data"] if data["status"] == "success" else []
        except requests.exceptions.RequestException as e:
            print(f"Error fetching metric names: {e}")
            return []
    
    def _fetch_single_metric(self, metric: str, start: int, end: int, step: int) -> Optional[Dict]:
        """Fetch data for a single metric"""
        try:
            params = {
                "query": metric,
                "start": start,
                "end": end,
                "step": step
            }
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return data if data["status"] == "success" else None
        except requests.exceptions.RequestException as e:
            print(f"Error fetching metric {metric}: {e}")
            return None
        

    def convert_unix_to_local(unix_ts):
        # If the timestamp is in milliseconds, convert to seconds
        if unix_ts > 1e10:  # Rough check for ms
            unix_ts /= 1000

        local_time = datetime.fromtimestamp(unix_ts)
        return local_time.strftime('%Y-%m-%d %H:%M:%S')

    
    def collect_metrics(self, metrics: List[str], time_range: int = 300, step: int = 30) -> Dict[str, PrometheusMetric]:
        """
        Collect time-series data for specified metrics
        
        Args:
            metrics: List of metric names to collect
            time_range: Time range in seconds to collect data for
            step: Resolution in seconds
            
        Returns:
            Dictionary of metric names to PrometheusMetric objects
        """
        end = int(time.time())
        start = end - time_range
        results = {}
        
        # Fetch metrics in parallel
        futures = {
            self.executor.submit(self._fetch_single_metric, metric, start, end, step): metric
            for metric in metrics
        }
        
        for future in futures:
            metric = futures[future]
            try:
                data = future.result()
                if data and "data" in data and "result" in data["data"]:
                    processed = self._process_metric_data(data["data"]["result"])
                    results[metric] = PrometheusMetric(
                        name=metric,
                        values=processed,
                        labels=self._extract_common_labels(data["data"]["result"])
                    )
            except Exception as e:
                print(f"Error processing metric {metric}: {e}")
                
        return results
    
    def _process_metric_data(self, results: List[Dict]) -> List[Dict[str, Any]]:
        """Process raw metric data into structured format"""
        processed = []
        for result in results:
            metric = result.get("metric", {})
            values = result.get("values", [])
            for timestamp, value in values:
                timestamp = self.convert_unix_to_local(timestamp) if timestamp > 1e10 else timestamp
                processed.append({
                    "timestamp": timestamp,
                    "value": float(value) if value else None,
                    "labels": metric
                })
        return processed
    
    def _extract_common_labels(self, results: List[Dict]) -> Dict[str, str]:
        """Extract common labels from a metric's results"""
        if not results:
            return {}
        
        common_labels = {}
        first_metric = results[0].get("metric", {})
        
        for label in first_metric:
            if all(label in r.get("metric", {}) and r["metric"][label] == first_metric[label] for r in results):
                common_labels[label] = first_metric[label]
                
        return common_labels
    
    def get_valuable_metrics(self) -> List[str]:
        all_metrics = self.get_all_metric_names()
        if not all_metrics:
            return []

        prompt = f"""
    You are an expert DevOps and SRE specialist. Given a list of Prometheus metrics scraped from a target, identify all valuable metrics that should be monitored to ensure comprehensive system reliability, performance, availability, and resource usage monitoring.

Include:
- Error and failure counters
- Request rates and totals
- Latency metrics including histograms (buckets, counts, sums)
- Resource usage and garbage collection metrics
- Availability and health metrics
- Prometheus scrape performance metrics
- Metrics indicating system degradation or user impact, including signs of throttling, saturation, retries, backpressure, and unexpected limits
- Any custom metrics that reflect system health, user experience, or operational bottlenecks

Return ONLY a list of metrics in this format:
["metric1", "metric2", "metric3"]
Do NOT include any explanation.


    Input:
    {json.dumps(all_metrics)}
    """

        try:
            from llama3_request import query_llama3
            response = query_llama3(prompt).strip()

            # Try parsing as JSON
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                pass

            # Try parsing Python-style list
            try:
                import ast
                return ast.literal_eval(response)
            except Exception:
                pass

            # Try regex extraction
            match = re.search(r'\[.*\]', response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    try:
                        return ast.literal_eval(match.group(0))
                    except Exception:
                        pass

            logger.warning("Could not parse LLM response as JSON, falling back to all metrics")
            return all_metrics

        except Exception as e:
            logger.error(f"Error getting valuable metrics from LLM: {e}")
            return all_metrics
        
    def query_metric(self, query: str, time_range: str = "1h") -> Dict[str, Any]:
        """
        Pull live metric data from Prometheus for a specific query and time range.
        
        Args:
            query: The PromQL query to execute
            time_range: Time range string (e.g., "1h", "30m", "2d")
            
        Returns:
            Dictionary containing:
            - metric_name: The name of the metric
            - values: List of timestamp-value pairs
            - labels: Dictionary of metric labels
            - query: The original query
            - time_range: The requested time range
        """
        try:
            # Parse time range string into seconds
            range_seconds = self._parse_time_range(time_range)
            end = int(time.time())
            start = end - range_seconds
            
            # Get step size based on time range (1 point per minute for ranges under 1h,
            # 1 point per 5 minutes for longer ranges)
            step = 60 if range_seconds <= 3600 else 300
            
            params = {
                "query": query,
                "start": start,
                "end": end,
                "step": step
            }
            
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if data["status"] != "success" or not data["data"]["result"]:
                return {
                    "metric_name": query,
                    "values": [],
                    "labels": {},
                    "query": query,
                    "time_range": time_range,
                    "error": "No data returned"
                }
                
            # Process the first result (assuming single time series for simplicity)
            result = data["data"]["result"][0]
            metric_name = result["metric"].get("__name__", query)
            labels = {k: v for k, v in result["metric"].items() if k != "__name__"}
            values = [
                {
                    "timestamp": timestamp,
                    "value": float(value) if value else None
                }
                for timestamp, value in result["values"]
            ]
            
            return {
                "metric_name": metric_name,
                "values": values,
                "labels": labels,
                "query": query,
                "time_range": time_range
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error querying metric {query}: {e}")
            return {
                "metric_name": query,
                "values": [],
                "labels": {},
                "query": query,
                "time_range": time_range,
                "error": str(e)
            }

    def _parse_time_range(self, time_range: str) -> int:
        """
        Parse time range string into seconds.
        Supports formats like:
        - "30m" (30 minutes)
        - "2h" (2 hours)
        - "1d" (1 day)
        """
        try:
            unit = time_range[-1].lower()
            value = int(time_range[:-1])
            
            if unit == 's':
                return value
            elif unit == 'm':
                return value * 60
            elif unit == 'h':
                return value * 3600
            elif unit == 'd':
                return value * 86400
            else:
                raise ValueError(f"Unknown time unit: {unit}")
        except (ValueError, IndexError):
            raise ValueError(f"Invalid time range format: {time_range}. Use format like '30m', '2h', '1d'")


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)  # Enable debug logging to console

    collector = PrometheusCollector(prometheus_url="http://localhost:9090")

    print("\n--- Fetching All Metrics ---")
    all_metrics = collector.get_all_metric_names()
    print(json.dumps(all_metrics, indent=2))

    print("\n--- Fetching Valuable Metrics ---")
    valuable_metrics = collector.get_valuable_metrics()
    print(json.dumps(valuable_metrics, indent=2))


