"""MySQL database connection helper using PyMySQL.

Exposes both a plain ``get_db_connection()`` helper (used by the model layer)
and a thin ``Database`` wrapper with query shortcuts.
"""

import pymysql
from flask import current_app


# Read MySQL settings from app config so credentials stay out of model files.
def get_db_connection():
    """Create and return a MySQL connection using app config."""
    return pymysql.connect(
        host=current_app.config["DB_HOST"],
        port=current_app.config["DB_PORT"],
        user=current_app.config["DB_USER"],
        password=current_app.config["DB_PASSWORD"],
        database=current_app.config["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
    )


class Database:
    """Thin helper around PyMySQL connections, cursors, and raw SQL."""

    def __init__(self, connection=None):
        self.connection = connection or self.connect()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    @staticmethod
    def connect():
        """Create and return a MySQL connection using app config."""
        return get_db_connection()

    @classmethod
    def fetch_all(cls, sql: str, params: tuple = ()) -> list:
        """Run a SELECT and return every row as a dict."""
        connection = cls.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                return list(cursor.fetchall())
        finally:
            connection.close()

    @classmethod
    def fetch_one(cls, sql: str, params: tuple = ()):
        """Run a SELECT and return the first row, or None."""
        connection = cls.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchone()
        finally:
            connection.close()

    @classmethod
    def execute(cls, sql: str, params: tuple = ()) -> int:
        """Run INSERT/UPDATE/DELETE and return the affected row count."""
        connection = cls.connect()
        try:
            with connection.cursor() as cursor:
                row_count = cursor.execute(sql, params)
            # Commit single statements here so callers do not have to remember.
            connection.commit()
            return row_count
        finally:
            connection.close()

    @classmethod
    def insert(cls, sql: str, params: tuple = ()) -> int:
        """Run an INSERT and return the new row id."""
        connection = cls.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                new_id = cursor.lastrowid
            connection.commit()
            return new_id
        finally:
            connection.close()
