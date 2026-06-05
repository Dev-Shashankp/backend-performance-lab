from __future__ import annotations

import os
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Query

from app.cache import TTLCache
from app.db import connect, get_db_path

app = FastAPI(title="Backend Performance Bottleneck Lab", version="1.0.0")
cache = TTLCache(ttl_seconds=30, max_items=512)


def app_mode() -> str:
    mode = os.getenv("APP_MODE", "optimized").lower().strip()
    if mode not in {"baseline", "optimized"}:
        return "optimized"
    return mode


def row_to_dict(row: Any) -> dict[str, Any]:
    return dict(row)


@app.get("/health")
def health() -> dict[str, Any]:
    db_path = get_db_path()
    return {"status": "ok", "mode": app_mode(), "db_exists": db_path.exists(), "db_path": str(db_path)}


@app.get("/api/items/search")
def search_items(
    category: str = Query(..., min_length=1, max_length=64),
    limit: int = Query(20, ge=1, le=100),
) -> dict[str, Any]:
    start = time.perf_counter()
    mode = app_mode()

    if mode == "baseline":
        results = baseline_search(category=category, limit=limit)
        cache_hit = False
    else:
        cache_key = f"category={category}|limit={limit}"
        cached = cache.get(cache_key)
        if cached is not None:
            return {
                "mode": mode,
                "cache_hit": True,
                "count": len(cached),
                "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                "items": cached,
            }
        results = optimized_search(category=category, limit=limit)
        cache.set(cache_key, results)
        cache_hit = False

    return {
        "mode": mode,
        "cache_hit": cache_hit,
        "count": len(results),
        "duration_ms": round((time.perf_counter() - start) * 1000, 2),
        "items": results,
    }


@app.get("/api/items/{item_id}")
def get_item(item_id: int) -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute(
            "SELECT id, name, category, price, stock FROM items WHERE id = ?",
            (item_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return row_to_dict(row)



def baseline_search(category: str, limit: int) -> list[dict[str, Any]]:
    """Intentionally inefficient implementation for baseline measurements.

    Bottlenecks:
    - Reads the full table into application memory.
    - Filters and sorts in Python instead of the database.
    - Pulls wide text columns that are not needed by the endpoint response.
    """
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, name, category, price, stock, description FROM items"
        ).fetchall()

    filtered = [row_to_dict(row) for row in rows if row["category"] == category]
    filtered.sort(key=lambda item: item["price"])
    return [
        {
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "price": item["price"],
            "stock": item["stock"],
        }
        for item in filtered[:limit]
    ]


def optimized_search(category: str, limit: int) -> list[dict[str, Any]]:
    """Optimized implementation for the same response contract.

    Improvements:
    - Uses WHERE filtering in SQLite.
    - Uses ORDER BY and LIMIT in SQLite.
    - Selects only fields required by API clients.
    - Benefits from the idx_items_category_price covering index created by scripts/apply_optimizations.py.
    """
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, name, category, price, stock
            FROM items
            WHERE category = ?
            ORDER BY price ASC
            LIMIT ?
            """,
            (category, limit),
        ).fetchall()
    return [row_to_dict(row) for row in rows]
