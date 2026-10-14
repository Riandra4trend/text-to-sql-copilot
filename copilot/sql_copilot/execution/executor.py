"""Run a guarded statement with a timeout and return typed, JSON-ready rows.

DuckDB has no statement timeout setting, so the statement runs on a worker thread and the cursor is
interrupted when the deadline passes. Results are cached by the final SQL text, which already carries the
principal's row scope and the warehouse file's fingerprint, so two scopes can never share an entry.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import suppress
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

import duckdb
from pydantic import BaseModel, ConfigDict

from ..errors import QueryFailedError, QueryTimeoutError
from .cache import ResultCache
from .warehouse import Warehouse

TKind = Literal["number", "date", "timestamp", "boolean", "text"]
NUMERIC_MARKERS = ("INT", "DECIMAL", "DOUBLE", "FLOAT", "REAL", "NUMERIC")
INTERRUPT_GRACE_S = 2.0
WORKERS = 4


class ResultColumn(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    type: str
    kind: TKind


class QueryResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    columns: tuple[ResultColumn, ...]
    rows: tuple[tuple[Any, ...], ...]
    truncated: bool
    elapsed_ms: float
    cached: bool = False


def column_kind(type_name: str) -> TKind:
    upper = type_name.upper()
    if upper.startswith("TIMESTAMP"):
        return "timestamp"
    if upper == "DATE":
        return "date"
    if upper == "BOOLEAN":
        return "boolean"
    return "number" if any(marker in upper for marker in NUMERIC_MARKERS) else "text"


def to_json_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    return value


class Executor:
    def __init__(self, warehouse: Warehouse, timeout_s: float, max_rows: int, cache: ResultCache | None = None) -> None:
        self._warehouse = warehouse
        self._timeout_s = timeout_s
        self._max_rows = max_rows
        self._cache = cache
        self._pool = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="query")

    def _fetch(self, cursor: duckdb.DuckDBPyConnection, sql: str) -> tuple[list[ResultColumn], list[tuple[Any, ...]]]:
        relation = cursor.execute(sql)
        description = relation.description or []
        columns = [
            ResultColumn(name=str(item[0]), type=str(item[1]), kind=column_kind(str(item[1]))) for item in description
        ]
        return columns, relation.fetchmany(self._max_rows + 1)

    def run(self, sql: str) -> QueryResult:
        key = f"{self._warehouse.fingerprint}\n{sql}"
        if self._cache is not None and (hit := self._cache.get(key)) is not None:
            return hit.model_copy(update={"cached": True})
        started = time.perf_counter()
        cursor = self._warehouse.cursor()
        future = self._pool.submit(self._fetch, cursor, sql)
        try:
            columns, rows = future.result(timeout=self._timeout_s)
        except FutureTimeout as error:
            cursor.interrupt()
            with suppress(Exception):
                future.result(timeout=INTERRUPT_GRACE_S)
            raise QueryTimeoutError(details={"timeout_seconds": self._timeout_s}) from error
        except duckdb.Error as error:
            raise QueryFailedError(details={"stage": "execute"}, feedback=str(error)) from error
        finally:
            cursor.close()
        result = QueryResult(
            columns=tuple(columns),
            rows=tuple(tuple(to_json_value(value) for value in row) for row in rows[: self._max_rows]),
            truncated=len(rows) > self._max_rows,
            elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        if self._cache is not None:
            self._cache.put(key, result)
        return result

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
