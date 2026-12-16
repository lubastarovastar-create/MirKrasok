"""SQLite schema for the Мир красок desktop application."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().with_name("mir_krasok.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with get_connection() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, login TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL, role TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS models(
            id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL,
            subcategory TEXT, image_path TEXT, product_name TEXT NOT NULL,
            production TEXT NOT NULL, description TEXT, composition TEXT,
            base_price REAL NOT NULL DEFAULT 0 CHECK(base_price>=0),
            UNIQUE(product_name,production));
        CREATE TABLE IF NOT EXISTS variants(
            id INTEGER PRIMARY KEY AUTOINCREMENT, variant_name TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS stock_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, model_id INTEGER NOT NULL,
            variant_id INTEGER NOT NULL, available_quantity INTEGER NOT NULL DEFAULT 0 CHECK(available_quantity>=0),
            variant_price REAL NOT NULL DEFAULT 0 CHECK(variant_price>=0),
            UNIQUE(model_id,variant_id),
            FOREIGN KEY(model_id) REFERENCES models(id), FOREIGN KEY(variant_id) REFERENCES variants(id));
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, external_order_no INTEGER UNIQUE,
            user_id INTEGER NOT NULL, order_date TEXT NOT NULL, total REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Оформлен',
            FOREIGN KEY(user_id) REFERENCES users(id));
        CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL,
            stock_item_id INTEGER NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0),
            unit_price REAL NOT NULL CHECK(unit_price>=0),
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY(stock_item_id) REFERENCES stock_items(id));
        CREATE TABLE IF NOT EXISTS import_log(
            source TEXT PRIMARY KEY, imported_at TEXT NOT NULL, details TEXT);
        -- Separate historic web analytics dataset (not joined to operational orders)
        CREATE TABLE IF NOT EXISTS analytics_sessions(
            session_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, session_start TEXT NOT NULL,
            device_type TEXT NOT NULL, traffic_source TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS analytics_orders(
            order_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, session_id INTEGER NOT NULL,
            order_date TEXT NOT NULL, status TEXT NOT NULL, discount_percent INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS analytics_models(
            model_id INTEGER PRIMARY KEY, model_name TEXT NOT NULL, category TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS analytics_order_items(
            order_item_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, model_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL, unit_price REAL NOT NULL);
        """)
