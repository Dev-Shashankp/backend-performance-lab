from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "items.db"


def create_database(rows: int) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    rng = random.Random(42)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute(
            """
            CREATE TABLE items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        batch = []
        for item_id in range(1, rows + 1):
            category = f"cat-{rng.randint(1, 100)}"
            price = round(rng.uniform(1.0, 500.0), 2)
            stock = rng.randint(0, 500)
            batch.append(
                (
                    item_id,
                    f"Item {item_id}",
                    category,
                    price,
                    stock,
                    "Long product description " + ("x" * 100),
                )
            )

        conn.executemany(
            "INSERT INTO items (id, name, category, price, stock, description) VALUES (?, ?, ?, ?, ?, ?)",
            batch,
        )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=20_000, help="Number of item rows to seed")
    args = parser.parse_args()
    create_database(args.rows)
    print(f"Created {DB_PATH} with {args.rows} rows")
