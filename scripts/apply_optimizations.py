from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "items.db"


def apply() -> None:
    if not DB_PATH.exists():
        raise SystemExit("items.db not found. Run: python scripts/create_db.py --rows 50000")
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_items_category_price ON items(category, price)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_items_id ON items(id)")
        conn.execute("ANALYZE")
        conn.commit()
    finally:
        conn.close()
    print("Applied indexes: idx_items_category_price, idx_items_id")


if __name__ == "__main__":
    apply()
