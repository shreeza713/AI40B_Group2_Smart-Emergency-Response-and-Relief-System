"""
MySQL database connection helper using PyMySQL.
Example usage inside a route:
    from app.utils.db import get_db_connection
    conn = get_db_connection()
"""

import pymysql
from flask import current_app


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
