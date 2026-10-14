"""Cost guard: price the final, rewritten statement from the planner's row estimates before running it.

DuckDB's EXPLAIN (never EXPLAIN ANALYZE, which runs the query) reports an estimated cardinality for every
operator. The largest one is a fair proxy for the work a statement implies: a join on a non-key column that
fans out shows up here even though its syntax looks harmless. Estimates can be far off, so the executor's
timeout catches what they miss.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import duckdb

from .. import messages
from ..errors import QueryFailedError, QueryTooExpensiveError
from .model import CostEstimate, Notice, notice

CARDINALITY_KEY = "Estimated Cardinality"


def _cardinalities(node: dict[str, Any]) -> Iterator[int]:
    value = (node.get("extra_info") or {}).get(CARDINALITY_KEY)
    if isinstance(value, str) and value.isdigit():
        yield int(value)
    elif isinstance(value, int):
        yield value
    for child in node.get("children") or []:
        yield from _cardinalities(child)


def peak_rows(plan: list[dict[str, Any]]) -> int:
    return max((value for node in plan for value in _cardinalities(node)), default=0)


def estimate(cursor: duckdb.DuckDBPyConnection, sql: str, budget: int) -> tuple[CostEstimate, Notice]:
    try:
        rows = cursor.execute(f"EXPLAIN (FORMAT JSON) {sql}").fetchall()
    except duckdb.Error as error:
        raise QueryFailedError(details={"stage": "explain"}, feedback=str(error)) from error
    plan = json.loads(rows[0][1]) if rows else []
    cost = CostEstimate(peak_rows=peak_rows(plan), budget=budget)
    if cost.peak_rows > budget:
        raise QueryTooExpensiveError(details=cost.model_dump())
    return cost, notice(messages.NOTICE_COST_CHECKED, rows=f"{cost.peak_rows:,}", budget=f"{budget:,}")
