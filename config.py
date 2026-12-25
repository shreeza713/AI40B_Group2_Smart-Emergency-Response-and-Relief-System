import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    APP_NAME = "ResponZa"
    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "dev-secret-key-change-in-production"
    )
    DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 40 * 1024 * 1024

    ANONYMIZED_EXPORT_MAX_RECORDS = int(
        os.environ.get("ANONYMIZED_EXPORT_MAX_RECORDS", "50000")
    )
    ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS = int(
        os.environ.get("ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS", "30")
    )
    ANONYMIZED_EXPORT_PREVIEW_MIN_INTERVAL_SECONDS = int(
        os.environ.get("ANONYMIZED_EXPORT_PREVIEW_MIN_INTERVAL_SECONDS", "3")
    )

    # MySQL database settings (used by app/utils/db.py)
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_NAME = os.environ.get("DB_NAME", "responza_db")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

    # Predefined administrator credentials (configured via environment variables)
    ADMIN_EMAIL = os.environ.get(
        "ADMIN_EMAIL", "adminresponza@gmail.com"
    ).strip().lower()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@123").strip()
    ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()

    # Emergency SMS reporting number used by offline / SMS report links
    EMERGENCY_SMS_NUMBER = os.environ.get("EMERGENCY_SMS_NUMBER", "100")

    # Optional Twilio SMS settings for OTP delivery
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
    TWILIO_SMS_FROM = os.environ.get("TWILIO_SMS_FROM", "")

    # Brevo email API settings for OTP and password reset emails
    BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "").strip()
    BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL", "").strip()
    BREVO_SENDER_NAME = os.environ.get("BREVO_SENDER_NAME", "RespONZa Alerts").strip()

    # Duplicate emergency report detection settings
    DUPLICATE_REPORT_WINDOW_MINUTES = int(
        os.environ.get("DUPLICATE_REPORT_WINDOW_MINUTES", "60")
    )
    DUPLICATE_REPORT_DISTANCE_KM = float(
        os.environ.get("DUPLICATE_REPORT_DISTANCE_KM", "1.0")
    )
