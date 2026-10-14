"""Execution accuracy: does the candidate's result equal the gold result?

Two results are equal when they hold the same rows as a multiset, or in the same order when the question asks
for an order, under some ordering of the candidate's columns (column names and order are not part of the
answer). Numbers match within an absolute tolerance of 0.01 plus a tiny relative one, so a DECIMAL sum and the
same sum computed as a DOUBLE agree. Execution accuracy can accept a wrong query that matches by luck on one
database, which is why the seed plants traps that separate the usual wrong queries from the right one.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from itertools import permutations
from typing import Any

ABSOLUTE_TOLERANCE = 0.01
RELATIVE_TOLERANCE = 1e-9
MAX_PERMUTED_COLUMNS = 6


def normalise_value(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int | float | Decimal):
        return float(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    return str(value)


def values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, float) and isinstance(right, float):
        return abs(left - right) <= ABSOLUTE_TOLERANCE + RELATIVE_TOLERANCE * max(abs(left), abs(right))
    return bool(left == right)


def rows_equal(left: Sequence[Any], right: Sequence[Any]) -> bool:
    return len(left) == len(right) and all(values_equal(a, b) for a, b in zip(left, right, strict=True))


def _same_rows(gold: list[tuple[Any, ...]], candidate: list[tuple[Any, ...]], ordered: bool) -> bool:
    if ordered:
        return all(rows_equal(g, c) for g, c in zip(gold, candidate, strict=True))
    unused = list(candidate)
    for row in gold:
        match = next((index for index, other in enumerate(unused) if rows_equal(row, other)), None)
        if match is None:
            return False
        unused.pop(match)
    return True


def results_match(gold: Sequence[Sequence[Any]], candidate: Sequence[Sequence[Any]], ordered: bool = False) -> bool:
    gold_rows = [tuple(normalise_value(v) for v in row) for row in gold]
    candidate_rows = [tuple(normalise_value(v) for v in row) for row in candidate]
    if len(gold_rows) != len(candidate_rows):
        return False
    if not gold_rows:
        return True
    width = len(gold_rows[0])
    if any(len(row) != width for row in (*gold_rows, *candidate_rows)):
        return False
    orders = permutations(range(width)) if width <= MAX_PERMUTED_COLUMNS else [tuple(range(width))]
    for order in orders:
        reordered = [tuple(row[index] for index in order) for row in candidate_rows]
        if _same_rows(gold_rows, reordered, ordered):
            return True
    return False
