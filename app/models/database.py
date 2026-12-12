import pymysql
from werkzeug.security import generate_password_hash

import config


class Database:
    def __init__(self):
        self.__connection = pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def fetch_one(self, query, params=None):
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        return result

    def fetch_all(self, query, params=None):
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results

    def execute(self, query, params=None):
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        self.__connection.commit()
        last_id = cursor.lastrowid
        cursor.close()
        return last_id

    def ensure_column(self, table, column, definition):
        row = self.fetch_one(
            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s",
            (table, column),
        )
        if not row:
            self.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def close(self):
        self.__connection.close()

    @staticmethod
    def create_tables():
        db = Database()
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(150) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INT AUTO_INCREMENT PRIMARY KEY,
                ref VARCHAR(16) NOT NULL UNIQUE,
                emergency_type VARCHAR(32) NOT NULL,
                description TEXT,
                place VARCHAR(150) NOT NULL,
                lat DECIMAL(9, 6) NOT NULL,
                lng DECIMAL(9, 6) NOT NULL,
                created_at DATETIME NOT NULL,
                severity VARCHAR(10) NOT NULL DEFAULT 'medium',
                confidence INT NOT NULL DEFAULT 0,
                duplicate_of VARCHAR(16) NULL,
                is_duplicate TINYINT(1) NOT NULL DEFAULT 0,
                override_severity VARCHAR(10) NULL,
                override_by VARCHAR(100) NULL,
                override_at DATETIME NULL
            )
        """)
        db.ensure_column(
            "reports", "severity", "VARCHAR(10) NOT NULL DEFAULT 'medium'"
        )
        db.ensure_column("reports", "confidence", "INT NOT NULL DEFAULT 0")
        db.ensure_column("reports", "duplicate_of", "VARCHAR(16) NULL")
        db.ensure_column(
            "reports", "is_duplicate", "TINYINT(1) NOT NULL DEFAULT 0"
        )
        db.ensure_column("reports", "override_severity", "VARCHAR(10) NULL")
        db.ensure_column("reports", "override_by", "VARCHAR(100) NULL")
        db.ensure_column("reports", "override_at", "DATETIME NULL")
        db.execute("""
            CREATE TABLE IF NOT EXISTS report_media (
                id INT AUTO_INCREMENT PRIMARY KEY,
                report_id INT NOT NULL,
                kind VARCHAR(10) NOT NULL,
                filename VARCHAR(255) NOT NULL,
                size_label VARCHAR(20) NOT NULL,
                compressed TINYINT(1) NOT NULL DEFAULT 0,
                FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS sos_alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                ref VARCHAR(16) NOT NULL UNIQUE,
                emergency_type VARCHAR(32) NOT NULL,
                mode VARCHAR(16) NOT NULL,
                place VARCHAR(150) NOT NULL,
                lat DECIMAL(9, 6) NOT NULL,
                lng DECIMAL(9, 6) NOT NULL,
                command TEXT,
                summary TEXT,
                created_at DATETIME NOT NULL
            )
        """)

        admin = db.fetch_one(
            "SELECT * FROM users WHERE email = %s",
            ("lamichhaneyusna5@gmail.com",),
        )
        if not admin:
            db.execute(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                (
                    "Yusna",
                    "lamichhaneyusna5@gmail.com",
                    generate_password_hash("admin123"),
                    "admin",
                ),
            )

        db.close()
