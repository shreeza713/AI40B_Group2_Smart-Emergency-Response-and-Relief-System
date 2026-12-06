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
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", 3306))
    DB_NAME = os.environ.get("DB_NAME", "responza_db")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "y00nbensamsunoosoul713")
