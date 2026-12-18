import os
import smtplib
from email.mime.text import MIMEText
from typing import Dict

import requests


class Notifier:
    def __init__(self):
        self.slack_url = os.getenv("SLACK_WEBHOOK_URL", "")
        self.discord_url = os.getenv("DISCORD_WEBHOOK_URL", "")
        self.smtp_host = os.getenv("SMTP_HOST", "")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587") or 587)
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.email_from = os.getenv("EMAIL_FROM", "monitor@example.com")
        self.email_to = [addr.strip() for addr in os.getenv("EMAIL_TO", "").split(",") if addr.strip()]

    def send_slack(self, payload: Dict[str, str]):
        if not self.slack_url:
            return False
        requests.post(self.slack_url, json={"text": payload["text"]}, timeout=5)
        return True

    def send_discord(self, payload: Dict[str, str]):
        if not self.discord_url:
            return False
        requests.post(self.discord_url, json={"content": payload["text"]}, timeout=5)
        return True

    def send_email(self, subject: str, body: str):
        if not self.smtp_host or not self.email_to:
            return False
        message = MIMEText(body)
        message["Subject"] = subject
        message["From"] = self.email_from
        message["To"] = ", ".join(self.email_to)

        with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as client:
            if self.smtp_user and self.smtp_password:
                client.starttls()
                client.login(self.smtp_user, self.smtp_password)
            client.sendmail(self.email_from, self.email_to, message.as_string())
        return True

    def notify(self, alert: Dict[str, str]):
        payload = {"text": f"[Health Monitor] Anomaly detected: {alert['message']}\nScore: {alert['score']}"}
        results = {
            "slack": self.send_slack(payload),
            "discord": self.send_discord(payload),
            "email": self.send_email("Health Monitor Alert", payload["text"]),
        }
        return results
