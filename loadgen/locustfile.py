"""Steady synthetic traffic for the storefront demo.

Discount codes are a mix of valid, expired, and garbage values. The good build
ignores unknown codes; a regression in discount handling surfaces as errors.
"""

import random

from locust import HttpUser, between, task

CATEGORIES = ["books", "electronics", "garden", "kitchen", "outdoors", "toys"]
SEARCH_TERMS = ["lamp", "pro", "eco", "mug", "drone", "smart", "kettle"]
DISCOUNT_CODES = (
    [None] * 10                      # most shoppers don't use a code
    + ["WELCOME10", "SPRING15", "VIP20"] * 2
    + ["SUMMER2023", "FREESHIP", ""]  # expired / unknown / blank
)


class Shopper(HttpUser):
    wait_time = between(0.5, 2)

    @task(6)
    def browse(self):
        params = {"page": random.randint(1, 5)}
        if random.random() < 0.5:
            params["category"] = random.choice(CATEGORIES)
        self.client.get("/products", params=params, name="/products")

    @task(4)
    def view_product(self):
        self.client.get(f"/products/{random.randint(1, 5000)}", name="/products/{id}")

    @task(2)
    def search(self):
        self.client.get("/search", params={"q": random.choice(SEARCH_TERMS)}, name="/search")

    @task(2)
    def cart_total(self):
        self.client.post("/cart/total", json=self._cart(), name="/cart/total")

    @task(1)
    def checkout(self):
        self.client.post("/checkout", json=self._cart(), name="/checkout")

    @staticmethod
    def _cart():
        items = [
            {"product_id": random.randint(1, 5000), "quantity": random.randint(1, 3)}
            for _ in range(random.randint(1, 4))
        ]
        return {"items": items, "discount_code": random.choice(DISCOUNT_CODES)}
