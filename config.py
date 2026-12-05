import os


class Config:
    APP_NAME = "ResponZa"
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 40 * 1024 * 1024
