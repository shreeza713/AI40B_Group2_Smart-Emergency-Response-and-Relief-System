
import sqlite3
from pathlib import Path
from flask import Blueprint, render_template, request, jsonify

inventory_bp = Blueprint("inventory", __name__)

DB_PATH = Path(__file__).resolve().parents[2] / "inventory.db"


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- CREATE DATABASE TABLES ----------------

def init_inventory_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS camps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            location TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            camp_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            min_stock INTEGER NOT NULL DEFAULT 10,
            barcode TEXT UNIQUE,
            unit TEXT NOT NULL DEFAULT 'units',
            FOREIGN KEY (camp_id) REFERENCES camps(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES inventory(id)
        )
    """)

    # Add sample relief camps if they do not exist
    conn.execute("""
        INSERT OR IGNORE INTO camps (name, location)
        VALUES
        ('Kathmandu Relief Camp', 'Kathmandu'),
        ('Pokhara Relief Camp', 'Pokhara'),
        ('Lalitpur Relief Camp', 'Lalitpur')
    """)

    conn.commit()
    conn.close()

