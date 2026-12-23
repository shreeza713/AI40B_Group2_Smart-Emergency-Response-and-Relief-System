"""Create the MySQL database schema and seed data at app startup.

Runs ``database/responza_db_setup.sql`` so that the database, all tables,
foreign keys and seed data exist when ``python run.py`` starts the app.
The script is idempotent: it never drops tables or deletes data.
"""

from pathlib import Path

import pymysql
from flask import current_app, has_app_context

SETUP_SQL_PATH = (
    Path(__file__).resolve().parents[2] / "database" / "responza_db_setup.sql"
)


def split_sql_statements(script: str) -> list[str]:
    """Split an SQL script into single statements.

    Understands the ``DELIMITER`` command used for stored procedures and
    ignores blank lines and ``--`` comment lines.
    """
    statements = []
    buffer = []
    delimiter = ";"

    def flush():
        text = "\n".join(buffer).strip()
        buffer.clear()
        if text.endswith(delimiter):
            text = text[: -len(delimiter)].strip()
        if text:
            statements.append(text)

    for raw_line in script.splitlines():
        stripped = raw_line.strip()
        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1].strip()
            continue
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(raw_line)
        if stripped.endswith(delimiter):
            flush()

    if buffer:
        flush()
    return statements


def ensure_database() -> None:
    """Create the database, tables and seed data if they are missing."""
    if not has_app_context():
        raise RuntimeError("ensure_database() needs a Flask app context")

    config = current_app.config
    db_name = config["DB_NAME"]

    script = SETUP_SQL_PATH.read_text(encoding="utf-8")
    # The script creates and selects responza_db. Use the configured name.
    script = script.replace("responza_db", db_name)

    connection = pymysql.connect(
        host=config["DB_HOST"],
        port=config["DB_PORT"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            for statement in split_sql_statements(script):
                cursor.execute(statement)
    finally:
        connection.close()

    current_app.logger.info("Database '%s' is ready.", db_name)
