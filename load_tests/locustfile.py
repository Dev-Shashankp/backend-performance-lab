from __future__ import annotations

import random

from locust import HttpUser, between, task


class ItemSearchUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(10)
    def search_items_by_category(self) -> None:
        category = f"cat-{random.randint(1, 10)}"
        self.client.get(
            f"/api/items/search?category={category}&limit=20",
            name="/api/items/search?category=[hot-category]",
        )

    @task(1)
    def get_item(self) -> None:
        item_id = random.randint(1, 20000)
        self.client.get(f"/api/items/{item_id}", name="/api/items/[id]")
