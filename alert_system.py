import json
import smtplib
from email.mime.text import MIMEText
import requests
import ast

# ---------- Load anomalies from JSON ----------


def format_mitigation(mitigation_string):
    print(type(mitigation_string))
    try:
        return "\n\n".join(mitigation_string)
    except Exception as e:
        return f"Error parsing mitigation string: {e}"

# ---------- Format summary message ----------
def format_anomaly_summary(anomalies):
    count = len(anomalies)
    summary_lines = [
        f"🔔 Total anomalies detected: {count}"
    ]

    if count > 0:
        summary_lines.append(f"\n🚨 Top {min(count, 3)} Anomal{'y' if count == 1 else 'ies'}:\n")
        for i, anomaly in enumerate(anomalies[:3], 1):
            anomaly = anomaly.to_dict()
            try:
                summary_lines.append(
                    f"🔹 Anomaly {i}:\n"
                    f"• Target       : {anomaly['target']}\n"
                    f"• Metric       : {anomaly['metric']}\n"
                    f"• Reason       : {anomaly['reason']}\n"
                    f"• Category     : {anomaly['category']}\n"
                    f"• Timestamps   : {', '.join(anomaly['timestamps'])}\n"
                    f"• Mitigation   : {format_mitigation(anomaly['mitigation'])}\n"
                    f"• Justification: {anomaly['justification']}\n"
                )
            except Exception as e:
                summary_lines.append(f"⚠️ Failed to format anomaly {i}: {e}")

    return "\n".join(summary_lines)



# ---------- Email Alert ----------


# ---------- Slack Alert ----------
def send_slack_alert(message, webhook_url):
    try:
        response = requests.post(webhook_url, json={"text": message})
        if response.status_code == 200:
            print("✅ Slack alert sent.")
        else:
            print(f"❌ Slack error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"❌ Slack request failed: {e}")

# ---------- Main Alert Logic ----------
def alert_users(anomalies, email_config=None, slack_webhook=None):
    summary = format_anomaly_summary(anomalies)
    if len(anomalies)==0:
        return

    if email_config:
        send_email_alert("🚨 Prometheus Anomaly Alert", summary, email_config)

    if slack_webhook:
        send_slack_alert(summary, slack_webhook)

# ---------- Example Usage ----------
def alert(anomalies):

    

    slack_webhook_url = "https://hooks.slack.com/services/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"

    alert_users(anomalies,slack_webhook=slack_webhook_url)