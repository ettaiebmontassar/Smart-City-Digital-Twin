"""Runtime configuration for the AI / API service."""
import os


class Settings:
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "postgresql://smartcity:smartcity_pass@localhost:5432/smartcity"
    )
    JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret_change_me")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

    # Notification channels (optional — log-only when unset).
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
    SMTP_TLS = os.getenv("SMTP_TLS", "true").lower() in ("1", "true", "yes")
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    ALERT_FROM_EMAIL = os.getenv("ALERT_FROM_EMAIL", "alerts@smartcity.local")
    ALERT_TO_EMAIL = os.getenv("ALERT_TO_EMAIL", "")

    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")
    ALERT_TO_PHONE = os.getenv("ALERT_TO_PHONE", "")


settings = Settings()
