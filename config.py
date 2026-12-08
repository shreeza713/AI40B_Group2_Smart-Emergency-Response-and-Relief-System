"""
Simple configuration file for ResponZa.
Edit .env (copied from .env.example) to override values locally.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    APP_NAME = "ResponZa"
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    WTF_CSRF_ENABLED = True

    # MySQL database settings (used by app/models/database.py)
    DB_HOST = os.environ.get("DB_HOST")
    DB_PORT = int(os.environ.get("DB_PORT"))
    DB_NAME = os.environ.get("DB_NAME")
    DB_USER = os.environ.get("DB_USER")
    DB_PASSWORD = os.environ.get("DB_PASSWORD")
