import google.generativeai as genai
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import time

@dataclass
class Anomaly:
    category: str
    metric: str
    mitigation: str
    reason: str
    target: str
    timestamp: str
    value: float
    status_code: Optional[int] = None
    error_type: Optional[str] = None
    explanation: Optional[str] = None

    def to_dict(self):
        return {
            "category": self.category,
            "metric": self.metric,
            "mitigation": self.mitigation,
            "reason": self.reason,
            "target": self.target,
            "timestamp": self.timestamp,
            "value": self.value,
            "status_code": self.status_code,
            "error_type": self.error_type,
            "explanation": self.explanation
        }
    def get(self, attr_name: str) -> Any:
        return getattr(self, attr_name, None)

class AnomalyDetector:
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name=model_name)
        self.retry_delay = 5
        self.max_retries = 3
    
    def detect_anomalies(self, metrics_data: Dict[str, Any]) -> Dict[str, List[Anomaly]]:
        prompt = self._build_anomaly_detection_prompt(metrics_data)
        for attempt in range(self.max_retries):
            try:
                response = self.model.generate_content(prompt)
                anomalies = self._parse_response(response.text)
                return {"error_logs": anomalies}
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    raise
        return {"error_logs": []}

    
    def _build_anomaly_detection_prompt(self, data: Dict[str, Any]) -> str:
        """Construct the prompt for anomaly detection"""
        simplified_data = {}
        for metric_name, metric_info in data.items():
            if isinstance(metric_info, dict) and 'values' in metric_info:
                samples = metric_info['values']
                samples = samples[-5:] if len(samples) > 5 else samples
                simplified_data[metric_name] = samples
        return f"""
You are an expert SRE analyzing Prometheus/Grafana metrics. Identify anomalies in this data:

### Rules for Anomaly Detection:
1. **Flatlines**: Values stop changing for 3+ consecutive samples
2. **Spikes**: Sudden increases > 3x previous average
3. **Drops**: Sudden decreases to < 0.3x previous average
4. **Error Rates**: HTTP 4xx/5xx rates > 1%
5. **Thresholds**: Values exceeding expected ranges

### Output Format Requirements:
- Categorize each anomaly
- Include metric name, value, and timestamp
- Provide detailed mitigation suggestions with steps explained to mitigate the anomaly, if possible add upto 3 different mitigation plans and steps under each mitigation plan
- Format as JSON with "error_logs" array

### Example Output:
{{
  "error_logs": [
    {{
      "category": "application",
      "metric": "http_requests_total",
      "mitigation": ["Mitigation 1: .....", "Mitigation 2: .....", "Mitigation 3: ....."],
      "reason": "spike",
      "target": "service_a (pod-123)",
      "timestamp": "2025-06-05 12:34:56",
      "value": 1500,
      "status_code": 503,
      "explanation": "Sudden increase in HTTP requests with 503 errors"
    }}
  ]
}}

### Input Data:
{json.dumps(simplified_data, indent=2)}

Provide ONLY the JSON output, no additional text or explanations.
"""
    
    def _parse_response(self, response_text: str) -> List[Anomaly]:
        """Parse the model response into Anomaly objects"""
        try:
            # Clean the response text
            cleaned = response_text.strip()
            for marker in ["```json", "```"]:
                cleaned = cleaned.replace(marker, "")
            
            # Parse JSON
            parsed = json.loads(cleaned)
            
            # Convert to Anomaly objects
            anomalies = []
            for item in parsed.get("error_logs", []):
                try:
                    anomalies.append(Anomaly(
                        category=item.get("category", "application"),
                        metric=item["metric"],
                        mitigation=item["mitigation"],
                        reason=item["reason"],
                        target=item["target"],
                        timestamp=item["timestamp"],
                        value=float(item["value"]),
                        status_code=item.get("status_code"),
                        error_type=item.get("error_type"),
                        explanation=item.get("explanation")
                    ))
                except (KeyError, ValueError) as e:
                    print(f"Error parsing anomaly item: {e}")
            
            return anomalies
        except json.JSONDecodeError as e:
            print(f"Error parsing response JSON: {e}")
            return []
