tools = [
    {
        "name": "AnomalyDetector",
        "description": "Detects anomalies from Prometheus or Grafana metrics using rules like spikes, drops, error rates, and thresholds. Returns structured anomaly logs."
    },
    {
        "name": "PrioritizationEngine",
        "description": "Ranks anomalies based on severity, impact, scope, trend, and system dependencies. Outputs prioritized list with technical justifications."
    },
    {
        "name": "RecurringAnomalyDetector",
        "description": "Finds anomalies that repeatedly occurred in the past and are still happening, using a MongoDB history of previous anomalies."
    },
    {
        "name": "SlackNotifier",
        "description": "Sends a Slack alert summarizing the top anomalies based on severity and context. Requires a list of anomalies and a Slack webhook URL."
    }
]
