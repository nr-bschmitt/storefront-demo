"""Cart pricing and discount rules."""

from db import get_conn

# Active discount codes -> percent off.
DISCOUNTS = {
    "WELCOME10": 10,
    "SPRING15": 15,
    "VIP20": 20,
}


class PricingError(ValueError):
    pass


def discount_percent(code: str | None) -> int:
    if not code:
        return 0
    return DISCOUNTS.get(code.strip().upper(), 0)


def cart_total(items: list[dict], discount_code: str | None = None) -> dict:
    """Price a cart of {"product_id", "quantity"} items."""
    if not items:
        raise PricingError("cart is empty")

    conn = get_conn()
    try:
        subtotal = 0
        lines = []
        for item in items:
            row = conn.execute(
                "SELECT p.price_cents, i.quantity AS stock FROM products p "
                "LEFT JOIN inventory i ON i.product_id = p.id WHERE p.id = ?",
                (item["product_id"],),
            ).fetchone()
            if row is None:
                raise PricingError(f"unknown product {item['product_id']}")
            stock = row["stock"] or 0
            qty = min(item["quantity"], stock)
            line_total = row["price_cents"] * qty
            subtotal += line_total
            lines.append(
                {"product_id": item["product_id"], "quantity": qty, "line_total_cents": line_total}
            )
    finally:
        conn.close()

    pct = discount_percent(discount_code)
    discount = subtotal * pct // 100
    return {
        "lines": lines,
        "subtotal_cents": subtotal,
        "discount_percent": pct,
        "discount_cents": discount,
        "total_cents": subtotal - discount,
    }
