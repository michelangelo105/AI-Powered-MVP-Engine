import google.generativeai as genai
import json
from typing import List, Dict, Any
from dataclasses import dataclass
import time

@dataclass
class PrioritizedAnomaly:
    priority_rank: int
    target: str
    metric: str
    reason: str
    timestamps: List[str]
    category: str
    mitigation: str
    justification: str

    def to_dict(self):
        return {
            "priority_rank": self.priority_rank,
            "target": self.target,
            "metric": self.metric,
            "reason": self.reason,
            "timestamps": self.timestamps,
            "category": self.category,
            "mitigation": self.mitigation,
            "justification": self.justification
        }
    

class PrioritizationEngine:
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name=model_name)
        self.retry_delay = 5
        self.max_retries = 3
    
    def prioritize(self, anomalies: List[Dict[str, Any]]) -> List[PrioritizedAnomaly]:
        """
        Prioritize anomalies based on severity and impact
        
        Args:
            anomalies: List of anomaly dictionaries from detector
            
        Returns:
            List of PrioritizedAnomaly objects sorted by priority
        """
        if not anomalies:
            return []
            
        prompt = self._build_prioritization_prompt(anomalies)
        
        for attempt in range(self.max_retries):
            try:
                response = self.model.generate_content(prompt)
                prioritized = self._parse_response(response.text)
                return sorted(prioritized, key=lambda x: x.priority_rank)
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    raise
        
        return []
    
    def _build_prioritization_prompt(self, anomalies: List[Dict[str, Any]]) -> str:
        """Construct the prioritization prompt"""
        # Group similar anomalies to reduce prompt size
        grouped = self._group_similar_anomalies(anomalies)
        
        return f"""
You are a senior SRE triaging system anomalies. Prioritize these issues:

### Prioritization Criteria:
1. **Criticality**: Affects user experience or revenue
2. **Impact**: Potential system outage or data loss
3. **Scope**: Number of services/users affected
4. **Trend**: Increasing severity or frequency
5. **Dependencies**: Cascading failure potential

### Input Anomalies (Grouped):
{json.dumps(grouped, indent=2)}

### Output Requirements:
- JSON array sorted by priority (1 = highest)
- Include technical justification
- Strictly keep only one anomaly under one priority number
- Format each entry as shown below
- Detailed mitigation steps are required, if possible add upto 3 different mitigation plans and steps under each mitigation plan

### Output Format:
[
  {{
    "priority_rank": 1,
    "target": "service (instance)",
    "metric": "metric_name",
    "reason": "primary_issue",
    "timestamps": ["timestamp1", "timestamp2"],
    "category": "impact_type",
    "mitigation": ["Mitigation 1: .....", "Mitigation 2: .....", "Mitigation 3: ....."],
    "justification": "technical_reason_for_priority"
  }}
]

Provide ONLY the JSON output, no additional text or explanations.
"""
    
    def _group_similar_anomalies(self, anomalies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group similar anomalies to reduce prompt size"""
        groups = {}
        
        for anomaly in anomalies:
            key = (anomaly.get("target"), anomaly.get("metric"), anomaly.get("reason"))
            if key not in groups:
                groups[key] = {
                    "target": anomaly["target"],
                    "metric": anomaly["metric"],
                    "reason": anomaly["reason"],
                    "category": anomaly.get("category", "unknown"),
                    "mitigation": anomaly["mitigation"],
                    "timestamps": [],
                    "count": 0
                }
            
            timestamp = anomaly.get("timestamp")
            if timestamp:
                groups[key]["timestamps"].append(timestamp)

            groups[key]["count"] += 1
        
        return list(groups.values())
    
    def _parse_response(self, response_text: str) -> List[PrioritizedAnomaly]:
        """Parse the model response into PrioritizedAnomaly objects"""
        try:
            # Clean the response text
            cleaned = response_text.strip()
            for marker in ["```json", "```"]:
                cleaned = cleaned.replace(marker, "")
            
            # Parse JSON
            parsed = json.loads(cleaned)
            
            # Convert to PrioritizedAnomaly objects
            prioritized = []
            for item in parsed:
                try:
                    prioritized.append(PrioritizedAnomaly(
                        priority_rank=item["priority_rank"],
                        target=item["target"],
                        metric=item["metric"],
                        reason=item["reason"],
                        timestamps=item["timestamps"],
                        category=item["category"],
                        mitigation=item["mitigation"],
                        justification=item["justification"]
                    ))
                except (KeyError, ValueError) as e:
                    print(f"Error parsing prioritized item: {e}")
            
            return prioritized
        except json.JSONDecodeError as e:
            print(f"Error parsing response JSON: {e}")
            return []
