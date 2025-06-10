import google.generativeai as genai
from typing import Dict, Any
import logging
import os

logger = logging.getLogger(__name__)

class GeminiAnalyzer:
    def __init__(self, api_key: str, model_name: str = "models/gemini-2.0-flash"):
        self.api_key = api_key
        self.model_name = model_name
        self._setup_gemini()

    def _setup_gemini(self):
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(self.model_name)
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
            raise

    def decide_tools(self, metrics: Dict[str, Any]) -> Dict[str, bool]:
        prompt = self._build_prompt(metrics)

        try:
            logger.debug("Sending metrics to Gemini for analysis...")
            response = self.model.generate_content(prompt)
            decision = self._parse_response(response.text)
            logger.info(f"Gemini decision: {decision}")
            return decision
        except Exception as e:
            logger.error(f"Gemini failed to analyze metrics: {e}")
            return {
                "run_anomaly_detection": True,  # Fallback
                "run_other_tools": False
            }

    def _build_prompt(self, metrics: Dict[str, Any]) -> str:
        return (
        "You are a system monitoring assistant. Your job is to decide whether:\n"
        "1. Anomaly detection should be triggered.\n"
        "2. Any additional tools (like deep diagnostics, log analyzers) should be run.\n\n"
        "3. Notify slack channel if any of the anomalies are critical and needs attention.\n\n"

        "You must base your decision only on the given Prometheus-style metrics below.\n"
        "Return your output strictly as JSON in the following format:\n\n"

        "{\n"
        '  "run_anomaly_detection": true or false,\n'
        '  "run_other_tools": true or false,\n'
        '  "notify_slack": true or false,\n'
        '  "explanation": "Provide a clear, concise technical justification for both decisions."\n'
        "}\n\n"

        "### Rules:\n"
        "- Do not include extra text, markdown, or commentary.\n"
        "- Explain why you chose true or false for both fields clearly.\n"
        "- Be strict: return **only** a JSON object as your output.\n\n"
        "- Do not notify slack UNLESS the anomaly is like very costly and would cause a lot of trouble later.\n\n"

        "Example:\n"
        "{\n"
        '  "run_anomaly_detection": true,\n'
        '  "run_prioritiser": false,\n'
        '  "notify_slack": false,\n'
        '  "explanation": "Provide a clear, concise, and non-empty technical justification string for both decisions."\n'
        "}\n\n"

        "Now analyze the following metrics data:\n\n"
        f"{metrics}"
    )



    def _parse_response(self, text: str) -> dict:
        try:
            import re, json
            # Extract the first JSON-like object in the text (non-greedy)
            json_str = re.search(r"\{.*?\}", text, re.DOTALL).group(0)
            decision = json.loads(json_str)

            return {
                "run_anomaly_detection": bool(decision.get("run_anomaly_detection", True)),
                "run_other_tools": bool(decision.get("run_other_tools", False)),
                "notify_slack": bool(decision.get("notify_slack", False)),
               "explanation": decision.get("explanation", "")  # Get explanation or empty string if missing
           }
        except Exception as e:
            logger.error(f"Failed to parse Gemini response: {e}\nResponse text: {text}")
            return {
            "run_anomaly_detection": True,
            "run_other_tools": False,
            "notify_slack": False,
            "explanation": "Parsing failed, default decisions applied."
        }
