"""
Run this file to start the ResponZa web server:
    python run.py
"""

import os
from dotenv import load_dotenv

load_dotenv()  # Load .env BEFORE importing app / config

from app import create_app

app = create_app()

# Make sure all database tables exist before serving requests.
with app.app_context():
    from migrate_db import run_migrations
    run_migrations()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", 5000))
    app.run(host=host, port=port, debug=app.config["DEBUG"])
    app.run(host=host, port=port, debug=app.config["DEBUG"])
