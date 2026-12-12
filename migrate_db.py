"""Run safe SQL migrations against the configured MySQL database."""

import os

from app import create_app
from app.utils.db import get_db_connection

MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), "migrations")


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
                    path = os.path.join(MIGRATIONS_DIR, filename)
                    with open(path, "r", encoding="utf-8") as sql_file:
                        sql_text = sql_file.read()
                    for statement in [
                        stmt.strip()
                        for stmt in sql_text.split(";")
                        if stmt.strip()
                    ]:
                        cursor.execute(statement)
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
