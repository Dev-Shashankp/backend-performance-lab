from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "items.db"


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit("FAIL: items.db does not exist. Run scripts/create_db.py first.")
    conn = sqlite3.connect(DB_PATH)
    try:
        row_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        category_count = conn.execute("SELECT COUNT(DISTINCT category) FROM items").fetchone()[0]
        indexes = [row[1] for row in conn.execute("PRAGMA index_list(items)").fetchall()]
    finally:
        conn.close()
    if row_count <= 0 or category_count <= 0:
        raise SystemExit("FAIL: database has no usable data")
    print(f"PASS: rows={row_count}, categories={category_count}, indexes={indexes}")


if __name__ == "__main__":
    main()
