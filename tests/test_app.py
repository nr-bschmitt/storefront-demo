import os
import sys
import tempfile
from collections import Counter, deque

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient  # noqa: E402

import catalog  # noqa: E402
from main import app  # noqa: E402


def client():
    return TestClient(app)


def test_health():
    with client() as c:
        assert c.get("/health").json()["status"] == "ok"


def test_list_products():
    with client() as c:
        body = c.get("/products").json()
        assert len(body["products"]) == 50
        first = body["products"][0]
        assert {"id", "name", "stock", "avg_rating", "review_count"} <= first.keys()


def test_trending_aggregates_and_expires_views(monkeypatch):
    now = [100_000]
    monkeypatch.setattr(catalog.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(catalog, "_view_buckets", deque())
    monkeypatch.setattr(catalog, "_view_counts", Counter())

    for _ in range(100_000):
        catalog._record_view(1, "books")
    catalog._record_view(2, "toys")
    assert len(catalog._view_buckets) == 1
    assert len(catalog._view_buckets[0][1]) == 2
    assert catalog._trending_ids("books") == {1}
    assert catalog._trending_ids("toys") == {2}
    assert catalog._trending_ids(None) == {1, 2}

    now[0] += catalog.TRENDING_WINDOW_S
    catalog._record_view(3, "books")
    assert catalog._trending_ids("books") == {1, 3}
    now[0] += 1
    assert catalog._trending_ids(None) == {3}
    assert len(catalog._view_buckets) == 1
    assert catalog._view_counts == {(3, "books"): 1}


def test_trending_listing_and_product_detail(monkeypatch):
    monkeypatch.setattr(catalog, "_view_buckets", deque())
    monkeypatch.setattr(catalog, "_view_counts", Counter())
    with client() as c:
        first = c.get("/products").json()["products"]
        assert not any(product["trending"] for product in first)
        second = c.get("/products").json()["products"]
        assert sum(product["trending"] for product in second) == catalog.TRENDING_LIMIT
        assert c.get("/products/1").json()["trending"]


def test_get_product_and_404():
    with client() as c:
        assert c.get("/products/1").json()["id"] == 1
        assert c.get("/products/99999").status_code == 404


def test_search():
    with client() as c:
        assert c.get("/search", params={"q": "Lamp"}).status_code == 200


def test_cart_total_with_valid_discount():
    with client() as c:
        resp = c.post(
            "/cart/total",
            json={"items": [{"product_id": 2, "quantity": 1}], "discount_code": "VIP20"},
        )
        assert resp.status_code == 200
        assert resp.json()["discount_percent"] == 20


def test_checkout():
    with client() as c:
        resp = c.post("/checkout", json={"items": [{"product_id": 3, "quantity": 2}]})
        assert resp.status_code == 200
        assert "order_id" in resp.json()
