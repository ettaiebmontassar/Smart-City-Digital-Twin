"""Multi-channel alert notifications: email (SMTP), SMS (Twilio).

All channels degrade gracefully to structured logging when unconfigured, so
the platform runs out-of-the-box without external credentials.
"""
from __future__ import annotations

import smtplib
import threading
from email.mime.text import MIMEText

from .config import settings

LEVEL_CHANNELS = {
    "low": [],                       # dashboard only
    "medium": ["email"],
    "high": ["email"],
    "critical": ["email", "sms"],
}


def _send_email(subject: str, body: str) -> bool:
    if not (settings.SMTP_HOST and settings.ALERT_TO_EMAIL):
        print(f"[notify:email:log-only] {subject} :: {body}", flush=True)
        return False
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = settings.ALERT_FROM_EMAIL
    msg["To"] = settings.ALERT_TO_EMAIL
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as srv:
            if settings.SMTP_TLS:
                srv.starttls()
            if settings.SMTP_USER:
                srv.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            srv.send_message(msg)
        print(f"[notify:email] sent -> {settings.ALERT_TO_EMAIL}", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[notify:email:error] {exc}", flush=True)
        return False


def _send_sms(body: str) -> bool:
    if not (settings.TWILIO_ACCOUNT_SID and settings.ALERT_TO_PHONE):
        print(f"[notify:sms:log-only] {body}", flush=True)
        return False
    try:
        from twilio.rest import Client  # imported lazily; optional dependency

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=body, from_=settings.TWILIO_FROM_NUMBER, to=settings.ALERT_TO_PHONE
        )
        print(f"[notify:sms] sent -> {settings.ALERT_TO_PHONE}", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[notify:sms:error] {exc}", flush=True)
        return False


def dispatch(level: str, rule: str, message: str) -> list[str]:
    """Send an alert through the channels configured for its severity (blocking)."""
    channels = LEVEL_CHANNELS.get(level, [])
    subject = f"[Smart City][{level.upper()}] {rule}"
    sent = []
    for channel in channels:
        if channel == "email" and _send_email(subject, message):
            sent.append("email")
        elif channel == "sms" and _send_sms(f"{subject}: {message}"):
            sent.append("sms")
    return sent


def dispatch_async(level: str, rule: str, message: str) -> list[str]:
    """Fire notifications in the background so SMTP/SMS latency never blocks the
    high-frequency alert ingestion path. Returns the channels that *will* be used."""
    channels = LEVEL_CHANNELS.get(level, [])
    if channels:
        threading.Thread(
            target=dispatch, args=(level, rule, message), daemon=True
        ).start()
    return channels
