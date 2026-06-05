from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app, baseline_search, optimized_search


@pytest.fixture(scope="session", autouse=True)
def tiny_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    db_path = tmp_path_factory.mktemp("data") / "items.db"
    conn = sqlite3.connect(db_path)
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
    conn.executemany(
        "INSERT INTO items (id, name, category, price, stock, description) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, "A", "cat-1", 10.0, 5, "desc"),
            (2, "B", "cat-1", 5.0, 7, "desc"),
            (3, "C", "cat-2", 99.0, 1, "desc"),
        ],
    )
    conn.execute("CREATE INDEX idx_items_category_price ON items(category, price)")
    conn.commit()
    conn.close()
    os.environ["DB_PATH"] = str(db_path)
    yield db_path
    os.environ.pop("DB_PATH", None)


def test_health() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_baseline_and_optimized_return_same_ordered_items() -> None:
    baseline = baseline_search("cat-1", 20)
    optimized = optimized_search("cat-1", 20)
    assert baseline == optimized
    assert [item["id"] for item in optimized] == [2, 1]


def test_search_endpoint_optimized() -> None:
    os.environ["APP_MODE"] = "optimized"
    client = TestClient(app)
    response = client.get("/api/items/search?category=cat-1&limit=20")
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "optimized"
    assert body["count"] == 2
    assert body["items"][0]["price"] == 5.0
