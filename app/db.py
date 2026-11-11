"""SQLite storage for the demo storefront: schema, seed data, and connections."""

import os
import random
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "/tmp/storefront.db")

CATEGORIES = ["books", "electronics", "garden", "kitchen", "outdoors", "toys"]
ADJECTIVES = ["Classic", "Deluxe", "Eco", "Compact", "Pro", "Smart", "Vintage", "Ultra"]
NOUNS = ["Lamp", "Kettle", "Backpack", "Speaker", "Notebook", "Planter", "Drone", "Mug"]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(num_products: int = 5000, seed: int = 42) -> None:
    """Create and seed the database. Safe to call repeatedly."""
    rng = random.Random(seed)
    conn = get_conn()
    with conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price_cents INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS inventory (
                product_id INTEGER PRIMARY KEY REFERENCES products(id),
                quantity INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id),
                rating INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_reviews_product ON reviews(product_id);
            """
        )
        if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
            return

        for pid in range(1, num_products + 1):
            name = f"{rng.choice(ADJECTIVES)} {rng.choice(NOUNS)} {pid}"
            conn.execute(
                "INSERT INTO products (id, name, category, price_cents) VALUES (?, ?, ?, ?)",
                (pid, name, rng.choice(CATEGORIES), rng.randint(499, 19999)),
            )
            # A few products have no inventory row (discontinued items).
            if rng.random() > 0.05:
                conn.execute(
                    "INSERT INTO inventory (product_id, quantity) VALUES (?, ?)",
                    (pid, rng.randint(0, 250)),
                )
            for _ in range(rng.randint(0, 12)):
                conn.execute(
                    "INSERT INTO reviews (product_id, rating) VALUES (?, ?)",
                    (pid, rng.randint(1, 5)),
                )
    conn.close()
