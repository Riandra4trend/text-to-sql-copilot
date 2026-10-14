"""Member index: the values a question can filter on (branch names, cities, categories, channels and so on).

Values come from the warehouse itself, read once at start-up through trusted internal statements, and the
semantic layer adds governed synonyms such as "jkt" for Jakarta. A product is also known by its name without
the pack size ("beras premium"), but only when that short name is unique.
"""

from __future__ import annotations

import logging
from collections import Counter

from pydantic import BaseModel, ConfigDict
from sqlglot import exp

from ..execution.warehouse import Warehouse
from ..nlp.normalise import tokenize
from .layer import DIALECT, SemanticLayer
from .model import DimensionSpec

log = logging.getLogger("copilot.members")
PACK_WORDS = frozenset({"isi"})
PRODUCT_DIMENSION = "product"


class Member(BaseModel):
    model_config = ConfigDict(frozen=True)

    dimension: str
    value: str


class MemberIndex(BaseModel):
    model_config = ConfigDict(frozen=True)

    phrases: dict[tuple[str, ...], Member]
    values: dict[str, tuple[str, ...]]


def short_name(tokens: tuple[str, ...]) -> tuple[str, ...]:
    cut = next((index for index, token in enumerate(tokens) if any(char.isdigit() for char in token)), len(tokens))
    kept = list(tokens[:cut])
    while kept and kept[-1] in PACK_WORDS:
        kept.pop()
    return tuple(kept)


def distinct_values(warehouse: Warehouse, dimension: DimensionSpec) -> list[str]:
    query = exp.select(exp.column(dimension.column_name)).distinct().from_(dimension.entity).order_by("1")
    return [str(row[0]) for row in warehouse.query(query.sql(dialect=DIALECT))]


def build_member_index(layer: SemanticLayer, values: dict[str, list[str]]) -> MemberIndex:
    phrases: dict[tuple[str, ...], Member] = {}
    for dimension in layer.dimensions:
        if not dimension.members:
            continue
        known = values.get(dimension.name, [])
        for value in known:
            phrases.setdefault(tuple(tokenize(value)), Member(dimension=dimension.name, value=value))
        for value, synonyms in dimension.member_synonyms.items():
            if value not in known:
                log.warning("member synonym for an unknown value", extra={"dimension": dimension.name})
                continue
            for synonym in synonyms:
                phrases.setdefault(tuple(tokenize(synonym)), Member(dimension=dimension.name, value=value))
        if dimension.name == PRODUCT_DIMENSION:
            shorts = {value: short_name(tuple(tokenize(value))) for value in known}
            counts = Counter(shorts.values())
            for value, short in shorts.items():
                if short and counts[short] == 1:
                    phrases.setdefault(short, Member(dimension=dimension.name, value=value))
    return MemberIndex(phrases=phrases, values={name: tuple(items) for name, items in values.items()})


def load_member_index(layer: SemanticLayer, warehouse: Warehouse) -> MemberIndex:
    values = {d.name: distinct_values(warehouse, d) for d in layer.dimensions if d.members}
    return build_member_index(layer, values)
