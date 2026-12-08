"""
Run this file to start the ResponZa web server:
    python run.py
"""

import os
from dotenv import load_dotenv

<<<<<<< HEAD
from app import create_app
=======
load_dotenv()
>>>>>>> origin/main

from app import create_app
app = create_app()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", 5000))
    app.run(host=host, port=port, debug=app.config["DEBUG"])