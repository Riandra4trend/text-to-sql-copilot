"""Prices and product mix: the April 2026 price rise, rounding to Rp 100 and which goods a segment buys."""

from __future__ import annotations

from datetime import date

from .reference import (
    BAHAN_POKOK,
    BUMBU,
    HOREKA,
    HOREKA_FAVOURITES,
    KEBERSIHAN,
    MAKANAN_INSTAN,
    MINUMAN,
    PERAWATAN_DIRI,
    Product,
)

PRICE_RISE_DAY = date(2026, 4, 1)
PRICE_RISE = 1.04
CATEGORY_POPULARITY = {BAHAN_POKOK: 1.4, MAKANAN_INSTAN: 1.3, MINUMAN: 1.2, BUMBU: 1.0}
QUIET_CATEGORIES = frozenset({PERAWATAN_DIRI, KEBERSIHAN})


def round_hundred(value: float) -> int:
    return round(value / 100.0) * 100


def prices_on(product: Product, day: date) -> tuple[int, int]:
    """List price and unit cost on a day, both 4 percent higher from 1 April 2026."""
    multiplier = PRICE_RISE if day >= PRICE_RISE_DAY else 1.0
    return round_hundred(product.list_price * multiplier), round_hundred(product.unit_cost * multiplier)


def product_weight(product: Product, segment: str) -> float:
    base = CATEGORY_POPULARITY.get(product.category, 0.8 if product.category in QUIET_CATEGORIES else 1.0)
    return base * (2.0 if segment == HOREKA and product.category in HOREKA_FAVOURITES else 1.0)
