"""Build the warehouse file: generate CSV files in a temporary folder, load them with COPY, swap atomically.

Loading through CSV keeps the seed free of pandas or Arrow and is fast: DuckDB's COPY reads the files in one
pass. The finished file replaces the old one only after a checkpoint, so a failed seed never leaves a half
written warehouse behind.
"""

from __future__ import annotations

import csv
import logging
import os
import random
import shutil
import tempfile
from collections import Counter
from contextlib import ExitStack
from datetime import timedelta
from pathlib import Path
from typing import Any

import duckdb
from pydantic import BaseModel
from sql_copilot.version import app_version

from . import schema
from .config import SeedConfig
from .customers import CustomerPool, build_customers
from .orders import OrderGenerator, Sinks
from .reference import BRANCHES, PRODUCTS

log = logging.getLogger("warehouse.seed")
CSV_TABLES = (*schema.DATA_TABLES, schema.WAREHOUSE_INFO)


class SeedSummary(BaseModel):
    path: str
    customers: int
    orders: int
    cancelled: int
    order_lines: int
    returns: int


def _open_writers(folder: Path, stack: ExitStack) -> dict[str, Any]:
    writers: dict[str, Any] = {}
    for table in CSV_TABLES:
        handle = stack.enter_context((folder / f"{table}.csv").open("w", encoding="utf-8", newline=""))
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(schema.column_names(table))
        writers[table] = writer
    return writers


def _write_reference(writers: dict[str, Any], config: SeedConfig) -> None:
    for b in BRANCHES:
        writers[schema.BRANCHES].writerow(
            [b.branch_id, b.code, b.name, b.city, b.province, b.region, b.timezone, b.opened_on, b.manager_email]
        )
    for p in PRODUCTS:
        writers[schema.PRODUCTS].writerow(
            [p.product_id, p.sku, p.name, p.category, p.pack_size, p.list_price, p.unit_cost]
        )
    info = {
        "seed": config.seed,
        "start": config.start,
        "end": config.end,
        "as_of": config.as_of,
        "generator_version": app_version(),
    }
    for key, value in info.items():
        writers[schema.WAREHOUSE_INFO].writerow([key, value])


def _write_customers(writer: Any, pools: dict[int, CustomerPool]) -> int:
    customers = sorted((c for pool in pools.values() for c in pool.customers), key=lambda c: c.customer_id)
    for c in customers:
        writer.writerow(
            [c.customer_id, c.code, c.segment, c.branch.branch_id, c.branch.city, c.joined_on, c.credit_limit]
        )
    return len(customers)


def write_csv_files(folder: Path, config: SeedConfig) -> Counter[str]:
    rng = random.Random(config.seed)
    with ExitStack() as stack:
        writers = _open_writers(folder, stack)
        _write_reference(writers, config)
        pools = build_customers(rng, BRANCHES, config.customers_per_branch, config.start, config.end)
        customers = _write_customers(writers[schema.CUSTOMERS], pools)
        sinks = Sinks(
            writers[schema.ORDERS].writerow, writers[schema.ORDER_LINES].writerow, writers[schema.RETURNS].writerow
        )
        generator = OrderGenerator(rng, PRODUCTS, config.start, config.end)
        day = config.start
        while day <= config.end:
            for branch in BRANCHES:
                for planned in generator.plan_day(day, branch, pools[branch.branch_id], config.orders_per_branch_day):
                    generator.emit_order(planned, sinks, config.cancel_rate, config.base_return_rate)
            day += timedelta(days=1)
    counts = Counter(generator.counts)
    counts["customers"] = customers
    return counts


def _sql_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")


def load_csv_files(folder: Path, target: Path) -> None:
    connection = duckdb.connect(str(target))
    try:
        for table in CSV_TABLES:
            connection.execute(schema.create_table_sql(table))
            connection.execute(f"COPY {table} FROM '{_sql_path(folder / f'{table}.csv')}' (HEADER true)")
        connection.execute("CHECKPOINT")
    finally:
        connection.close()


def _remove(path: Path) -> None:
    for candidate in (path, path.with_name(path.name + ".wal")):
        if candidate.exists():
            candidate.unlink()


def build_warehouse(path: Path, config: SeedConfig) -> SeedSummary:
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(path.name + ".building")
    _remove(staging)
    folder = Path(tempfile.mkdtemp(prefix="warehouse-seed-"))
    try:
        counts = write_csv_files(folder, config)
        load_csv_files(folder, staging)
        _remove(path)
        os.replace(staging, path)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        _remove(staging)
    summary = SeedSummary(
        path=str(path),
        customers=counts["customers"],
        orders=counts["orders"],
        cancelled=counts["cancelled"],
        order_lines=counts["order_lines"],
        returns=counts["returns"],
    )
    log.info("warehouse built", extra=summary.model_dump())
    return summary
