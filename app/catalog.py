"""Product catalog queries."""

import time

from db import get_conn

PAGE_SIZE = 50
TRENDING_WINDOW_S = 24 * 3600
TRENDING_LIMIT = 10
IMPRESSIONS_PER_LISTING = 20

# (product_id, category, timestamp) for every product view and listing impression.
_views: list[tuple[int, str, float]] = []

_LIST_SQL = """
    SELECT p.id, p.name, p.category, p.price_cents,
           COALESCE(i.quantity, 0) AS stock,
           ROUND(AVG(r.rating), 2) AS avg_rating,
           COUNT(r.id) AS review_count
    FROM products p
    LEFT JOIN inventory i ON i.product_id = p.id
    LEFT JOIN reviews r ON r.product_id = p.id
    {where}
    GROUP BY p.id
    ORDER BY p.id
    LIMIT ? OFFSET ?
"""


def _record_view(product_id: int, category: str) -> None:
    _views.append((product_id, category, time.time()))


def _trending_ids(category: str | None) -> set[int]:
    """Most viewed products in the last 24h, optionally within one category."""
    cutoff = time.time() - TRENDING_WINDOW_S
    counts: dict[int, int] = {}
    for product_id, cat, ts in _views:
        if ts >= cutoff and (category is None or cat == category):
            counts[product_id] = counts.get(product_id, 0) + 1
    ranked = sorted(counts, key=counts.__getitem__, reverse=True)
    return set(ranked[:TRENDING_LIMIT])


def list_products(category: str | None = None, page: int = 1) -> list[dict]:
    where, params = "", []
    if category:
        where, params = "WHERE p.category = ?", [category]
    params += [PAGE_SIZE, (max(page, 1) - 1) * PAGE_SIZE]

    conn = get_conn()
    try:
        rows = conn.execute(_LIST_SQL.format(where=where), params).fetchall()
        products = [dict(row) for row in rows]
        trending = _trending_ids(category)
        for product in products:
            product["trending"] = product["id"] in trending
        for product in products[:IMPRESSIONS_PER_LISTING]:
            _record_view(product["id"], product["category"])
        return products
    finally:
        conn.close()


def get_product(product_id: int) -> dict | None:
    conn = get_conn()
    try:
        row = conn.execute(
            _LIST_SQL.format(where="WHERE p.id = ?"), [product_id, 1, 0]
        ).fetchone()
        if row is None:
            return None
        product = dict(row)
        product["trending"] = product["id"] in _trending_ids(product["category"])
        _record_view(product["id"], product["category"])
        return product
    finally:
        conn.close()


def search_products(query: str, limit: int = 20) -> list[dict]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, name, category, price_cents FROM products "
            "WHERE name LIKE ? ORDER BY id LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
