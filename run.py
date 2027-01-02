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

    # Ensure 2FA columns and audit log table exist.
    from app.utils.db import get_db_connection
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            for col, ddl in (
                ("totp_secret", "VARCHAR(64) NULL"),
                ("two_factor_enabled", "TINYINT(1) NOT NULL DEFAULT 0"),
            ):
                cursor.execute(
                    """
                    SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'users'
                      AND COLUMN_NAME = %s
                    LIMIT 1
                    """,
                    (col,),
                )
                if not cursor.fetchone():
                    cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INT NOT NULL AUTO_INCREMENT,
                    actor_id INT NULL,
                    target_user_id INT NULL,
                    action VARCHAR(64) NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", 5000))
    app.run(host=host, port=port, debug=app.config["DEBUG"])
