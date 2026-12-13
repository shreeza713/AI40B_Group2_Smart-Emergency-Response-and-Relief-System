"""Run safe SQL migrations against the configured MySQL database."""

import os

import pymysql

from app import create_app
from app.utils.db import get_db_connection

MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), "migrations")


def _column_exists(cursor, table_name: str, column_name: str) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = %s
          AND COLUMN_NAME = %s
        LIMIT 1
        """,
        (table_name, column_name),
    )
    return cursor.fetchone() is not None


def run_migrations():
    app = create_app()
    migration_files = sorted(
        name for name in os.listdir(MIGRATIONS_DIR) if name.endswith(".sql")
    )

    with app.app_context():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                for filename in migration_files:
                    if (
                        filename == "003_add_assigned_resources.sql"
                        and _column_exists(cursor, "emergency_reports", "assigned_resources")
                    ):
                        print(f"Skipped (already applied): {filename}")
                        continue

                    path = os.path.join(MIGRATIONS_DIR, filename)
                    with open(path, "r", encoding="utf-8") as sql_file:
                        sql_text = sql_file.read()
                    for statement in [
                        stmt.strip()
                        for stmt in sql_text.split(";")
                        if stmt.strip()
                    ]:
                        try:
                            cursor.execute(statement)
                        except pymysql.err.OperationalError as exc:
                            # Ignore duplicate column/key errors (1060, 1061) on re-runs.
                            if exc.args and exc.args[0] in (1060, 1061):
                                continue
                            raise
                    print(f"Applied migration: {filename}")
            connection.commit()
            print("All migrations completed successfully.")
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


if __name__ == "__main__":
    run_migrations()
