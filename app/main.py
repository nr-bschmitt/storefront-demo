"""Demo storefront API instrumented with New Relic APM."""

import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import catalog
import pricing
from db import init_db

APP_VERSION = os.environ.get("APP_VERSION", "dev")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Storefront demo", version=APP_VERSION, lifespan=lifespan)


class CartItem(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=20)


class Cart(BaseModel):
    items: list[CartItem]
    discount_code: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}


@app.get("/products")
def list_products(category: str | None = None, page: int = 1):
    return {"page": page, "products": catalog.list_products(category, page)}


@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = catalog.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    return product


@app.get("/search")
def search(q: str):
    return {"query": q, "results": catalog.search_products(q)}


def _price(cart: Cart) -> dict:
    try:
        return pricing.cart_total([i.model_dump() for i in cart.items], cart.discount_code)
    except pricing.PricingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/cart/total")
def cart_total(cart: Cart):
    return _price(cart)


@app.post("/checkout")
def checkout(cart: Cart):
    quote = _price(cart)
    return {"order_id": str(uuid.uuid4()), **quote}
