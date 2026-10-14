"""The synthetic warehouse: deterministic, internally consistent, and carrying the planted evaluation traps."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb
import pytest
from retail_warehouse.config import SeedConfig
from retail_warehouse.seed import build_warehouse

SMALL = SeedConfig(start=date(2026, 8, 1), end=date(2026, 9, 30))


def scalar(path: Path, sql: str) -> object:
    connection = duckdb.connect(str(path), read_only=True)
    try:
        return connection.execute(sql).fetchone()[0]
    finally:
        connection.close()


def checksum(path: Path) -> tuple[object, ...]:
    return tuple(
        scalar(path, sql)
        for sql in (
            "SELECT COUNT(*) FROM orders",
            "SELECT SUM(line_amount) FROM order_lines",
            "SELECT SUM(refund_amount) FROM returns",
            "SELECT STRING_AGG(customer_code, ',' ORDER BY customer_id) FROM customers",
        )
    )


def test_same_seed_builds_the_same_warehouse(tmp_path):
    first = build_warehouse(tmp_path / "a.duckdb", SMALL)
    second = build_warehouse(tmp_path / "b.duckdb", SMALL)
    assert first.model_dump(exclude={"path"}) == second.model_dump(exclude={"path"})
    assert checksum(tmp_path / "a.duckdb") == checksum(tmp_path / "b.duckdb")


def test_a_different_seed_builds_different_data(tmp_path):
    build_warehouse(tmp_path / "a.duckdb", SMALL)
    build_warehouse(tmp_path / "b.duckdb", SMALL.model_copy(update={"seed": 7}))
    assert checksum(tmp_path / "a.duckdb") != checksum(tmp_path / "b.duckdb")


def test_rebuilding_replaces_the_file_and_leaves_no_staging_file(tmp_path):
    target = tmp_path / "w.duckdb"
    build_warehouse(target, SMALL)
    build_warehouse(target, SMALL)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["w.duckdb"]


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError, match="end must not be before start"):
        SeedConfig(start=date(2026, 9, 1), end=date(2026, 8, 1))


def test_line_amounts_follow_quantity_price_and_discount(warehouse_path):
    assert (
        scalar(
            warehouse_path,
            "SELECT COUNT(*) FROM order_lines WHERE line_amount <> quantity * unit_price - discount_amount",
        )
        == 0
    )
    assert scalar(warehouse_path, "SELECT MIN(line_amount) > 0 AND MIN(quantity) > 0 FROM order_lines") is True


def test_every_foreign_key_resolves(warehouse_path):
    checks = {
        "order_lines.order_id": "SELECT COUNT(*) FROM order_lines l LEFT JOIN orders o USING (order_id) "
        "WHERE o.order_id IS NULL",
        "orders.customer_id": "SELECT COUNT(*) FROM orders o LEFT JOIN customers c USING (customer_id) "
        "WHERE c.customer_id IS NULL",
        "returns.order_line_id": "SELECT COUNT(*) FROM returns r LEFT JOIN order_lines l USING (order_line_id) "
        "WHERE l.order_line_id IS NULL",
        "customers.home_branch_id": "SELECT COUNT(*) FROM orders o JOIN customers c USING (customer_id) "
        "WHERE c.home_branch_id <> o.branch_id",
    }
    assert {name: scalar(warehouse_path, sql) for name, sql in checks.items()} == dict.fromkeys(checks, 0)


def test_returns_never_exceed_their_line_and_come_after_the_sale(warehouse_path):
    sql = """SELECT COUNT(*) FROM returns r JOIN order_lines l USING (order_line_id)
             JOIN orders o ON o.order_id = l.order_id
             WHERE r.quantity > l.quantity OR r.refund_amount > l.line_amount OR r.return_date <= o.order_date
                OR o.status <> 'completed'"""
    assert scalar(warehouse_path, sql) == 0


def test_trap_jayapura_has_sales_but_no_returns(warehouse_path):
    assert (
        scalar(warehouse_path, "SELECT COUNT(*) FROM orders JOIN branches USING (branch_id) WHERE branch_code = 'JYP'")
        > 100
    )
    assert (
        scalar(warehouse_path, "SELECT COUNT(*) FROM returns JOIN branches USING (branch_id) WHERE branch_code = 'JYP'")
        == 0
    )


def test_trap_returns_often_land_in_the_month_after_the_sale(warehouse_path):
    sql = """SELECT AVG(CASE WHEN date_trunc('month', r.return_date) > date_trunc('month', o.order_date)
                             THEN 1 ELSE 0 END)
             FROM returns r JOIN orders o USING (order_id)"""
    assert 0.2 < scalar(warehouse_path, sql) < 0.6


def test_trap_midnight_orders_are_on_the_previous_utc_day_in_every_time_zone(warehouse_path):
    sql = """SELECT COUNT(DISTINCT b.timezone) FROM orders o JOIN branches b USING (branch_id)
             WHERE day(o.order_date) = 1 AND CAST(o.ordered_at AS DATE) < o.order_date"""
    assert scalar(warehouse_path, sql) == 3


def test_cancelled_orders_exist_and_have_no_returns(warehouse_path):
    assert scalar(
        warehouse_path, "SELECT AVG(CASE WHEN status = 'cancelled' THEN 1.0 ELSE 0 END) FROM orders"
    ) == pytest.approx(0.04, abs=0.01)


def test_metadata_records_the_as_of_date(warehouse_path):
    assert scalar(warehouse_path, "SELECT value FROM warehouse_info WHERE key = 'as_of'") == "2026-10-14"


def test_customers_are_pseudonymous_codes(warehouse_path):
    assert (
        scalar(
            warehouse_path,
            "SELECT COUNT(*) FROM customers WHERE NOT regexp_matches(customer_code, '^PLG-[A-Z]{3}-[0-9]{4}$')",
        )
        == 0
    )
    assert scalar(warehouse_path, "SELECT COUNT(*) FROM branches WHERE manager_email NOT LIKE '%@example.invalid'") == 0
