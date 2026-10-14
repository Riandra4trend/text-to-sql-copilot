"""The warehouse connection: read-only, with external access disabled and the configuration locked.

A read-only DuckDB connection can still read and write files through table functions and COPY, so the
guardrails' allow-lists are backed by the database itself: file access, extension loading and SET are all
refused by DuckDB even if a statement slipped past the syntax checks.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import duckdb

from ..errors import WarehouseUnavailableError

HARDENED_CONFIG: dict[str, Any] = {
    "enable_external_access": False,
    "autoload_known_extensions": False,
    "autoinstall_known_extensions": False,
    "allow_community_extensions": False,
    "threads": 2,
    "memory_limit": "1GB",
    "lock_configuration": True,
}
INFO_TABLE = "warehouse_info"
AS_OF_KEY = "as_of"
START_KEY = "start"
END_KEY = "end"


class Warehouse:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise WarehouseUnavailableError(details={"path": path.name})
        self.path = path
        self._connection = duckdb.connect(str(path), read_only=True, config=HARDENED_CONFIG)
        rows = self._connection.execute(f"SELECT key, value FROM {INFO_TABLE}").fetchall()
        self.info: dict[str, str] = {str(key): str(value) for key, value in rows}

    def cursor(self) -> duckdb.DuckDBPyConnection:
        return self._connection.cursor()

    def query(self, sql: str, parameters: list[Any] | None = None) -> list[tuple[Any, ...]]:
        """Internal, trusted statements only (catalogue and member lookups); user SQL goes through the executor."""
        cursor = self.cursor()
        try:
            return cursor.execute(sql, parameters or []).fetchall()
        finally:
            cursor.close()

    def _date(self, key: str) -> date:
        return date.fromisoformat(self.info[key])

    @property
    def as_of(self) -> date:
        return self._date(AS_OF_KEY)

    @property
    def first_day(self) -> date:
        return self._date(START_KEY)

    @property
    def last_day(self) -> date:
        return self._date(END_KEY)

    @property
    def fingerprint(self) -> str:
        stat = self.path.stat()
        return f"{stat.st_size}-{stat.st_mtime_ns}"

    def close(self) -> None:
        self._connection.close()
