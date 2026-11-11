import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient  # noqa: E402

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
