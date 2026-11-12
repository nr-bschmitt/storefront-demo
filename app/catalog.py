"""Product catalog queries."""

from db import get_conn

PAGE_SIZE = 50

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


def list_products(category: str | None = None, page: int = 1) -> list[dict]:
    where, params = "", []
    if category:
        where, params = "WHERE p.category = ?", [category]
    params += [PAGE_SIZE, (max(page, 1) - 1) * PAGE_SIZE]

    conn = get_conn()
    try:
        rows = conn.execute(_LIST_SQL.format(where=where), params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_product(product_id: int) -> dict | None:
    conn = get_conn()
    try:
        row = conn.execute(
            _LIST_SQL.format(where="WHERE p.id = ?"), [product_id, 1, 0]
        ).fetchone()
        return dict(row) if row else None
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
