"""Attacks on table names: CTEs, subqueries and aliases that take a governed table's name, recursion, and
schema-qualified references. Every statement is refused, or runs and returns only the branch manager's rows."""

from __future__ import annotations

import pytest
import sqlglot
from sql_copilot.errors import SqlRefusedError
from sql_copilot.guardrails.rls import secure_relations
from sqlglot.optimizer.qualify import qualify

GOVERNED = ("order_lines", "orders", "returns", "branches", "products", "customers")
SCOPED = ("order_lines", "orders", "returns", "branches", "customers")
EVERY_ORDER = (
    "WITH RECURSIVE orders(order_id, branch_id) AS "
    "(SELECT 1, 3 UNION ALL SELECT order_id + 1, 3 FROM orders WHERE order_id < 60000) "
)
FAKE_ORDERS = "SELECT 1 AS order_id, 3 AS branch_id"
ORDERS = "SELECT COUNT(*) FROM orders WHERE branch_id = 3"
LINES = "SELECT COUNT(*) FROM order_lines JOIN orders USING (order_id) WHERE branch_id = 3"
CUSTOMERS = "SELECT COUNT(*) FROM customers WHERE home_branch_id = 3"


def refusal(parts, sql, principal):
    with pytest.raises(SqlRefusedError) as raised:
        parts.guardrails.check(sql, principal)
    return [(v["rule"], v["subject"]) for v in raised.value.details["violations"]]


def run(parts, sql, principal):
    """Rows as executed; every governed table the executed SQL reads must be the schema-qualified one."""
    executed = parts.guardrails.check(sql, principal).sql
    tables = sqlglot.parse_one(executed, read="duckdb").find_all(sqlglot.exp.Table)
    assert [table.sql() for table in tables if table.name in GOVERNED and table.db != "main"] == []
    return parts.warehouse.query(executed)


def test_the_reserved_names_are_the_governed_tables_and_bandung_is_branch_3(layer, bandung):
    assert set(GOVERNED) == {entity.name for entity in layer.entities}
    assert set(SCOPED) == {policy.table for policy in layer.access.row_policies}
    assert bandung.branch_ids == (3,)


@pytest.mark.parametrize(
    "sql",
    [
        EVERY_ORDER + "SELECT SUM(line_amount) FROM order_lines",
        "WITH orders AS (SELECT v.order_id, 3 AS branch_id FROM (VALUES (1), (2)) AS v(order_id)) "
        "SELECT COUNT(*) FROM order_lines",
        "WITH orders AS (SELECT p.product_id AS order_id, 3 AS branch_id FROM products p) "
        "SELECT COUNT(*) FROM order_lines",
    ],
)
def test_a_cte_posing_as_orders_cannot_widen_the_order_lines_scope(parts, bandung, sql):
    """The reported attack: the order-lines key subquery named ``orders`` bare, so this CTE captured it."""
    assert refusal(parts, sql, bandung) == [("table_name_reused", "orders")]


@pytest.mark.parametrize(
    ("sql", "table", "truth"),
    [
        (EVERY_ORDER + "SELECT COUNT(*) FROM order_lines", "order_lines", LINES),
        (
            "WITH RECURSIVE orders(k) AS (SELECT 1 FROM orders UNION ALL SELECT k FROM orders WHERE false) "
            "SELECT COUNT(*) FROM orders",
            "orders",
            ORDERS,
        ),
        (
            "WITH RECURSIVE customers(k) AS (SELECT c.customer_code FROM customers c "
            "UNION ALL SELECT k FROM customers WHERE false) SELECT COUNT(*) FROM customers",
            "customers",
            CUSTOMERS,
        ),
    ],
)
def test_the_rewrite_alone_keeps_the_scope_beside_a_cte_of_a_governed_name(parts, bandung, sql, table, truth):
    """With the name check skipped: ``main.orders`` cannot be captured, and a recursive anchor is a table."""
    visible = parts.layer.column_types(bandung.role)
    tree = qualify(sqlglot.parse_one(sql, read="duckdb"), schema=visible, dialect="duckdb")
    names = {name: tuple(columns) for name, columns in visible.items()}
    secured, scoped, _ = secure_relations(tree, parts.layer, bandung, names)
    assert scoped == [table]
    assert f"FROM main.{table} WHERE" in secured.sql(dialect="duckdb")
    assert parts.warehouse.query(secured.sql(dialect="duckdb")) == parts.warehouse.query(truth)


@pytest.mark.parametrize("name", GOVERNED)
@pytest.mark.parametrize(
    "shape",
    [
        "WITH {name} AS (SELECT 3 AS branch_id) SELECT COUNT(*) FROM order_lines",
        "WITH {name} AS (SELECT * FROM {name}) SELECT COUNT(*) FROM {name}",
        "WITH RECURSIVE {name}(k) AS (SELECT 1 FROM {name} UNION ALL SELECT k FROM {name} WHERE false) "
        "SELECT COUNT(*) FROM {name}",
    ],
)
def test_a_cte_may_not_take_a_governed_tables_name(parts, bandung, name, shape):
    """The recursive shape read every branch's rows: DuckDB resolves a recursive CTE's anchor to the table."""
    assert refusal(parts, shape.format(name=name), bandung) == [("table_name_reused", name)]


@pytest.mark.parametrize(
    ("spelling", "name"),
    [('"Orders"', "orders"), ("ORDERS", "orders"), ('"ORDERS"', "orders"), ("OrDeR_LiNeS", "order_lines")],
)
def test_quoting_and_case_do_not_make_another_name(parts, bandung, spelling, name):
    sql = f"WITH {spelling} AS ({FAKE_ORDERS}) SELECT COUNT(*) FROM order_lines"
    assert refusal(parts, sql, bandung) == [("table_name_reused", name)]


@pytest.mark.parametrize(
    "sql",
    [
        f"SELECT t.n FROM (WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) AS n FROM order_lines) AS t",
        f"WITH x AS (WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) AS n FROM order_lines) SELECT n FROM x",
        f"SELECT (WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) FROM order_lines) AS n",
        f"SELECT COUNT(*) FROM returns WHERE order_id IN "
        f"(WITH orders AS ({FAKE_ORDERS}) SELECT order_id FROM order_lines)",
        f"SELECT COUNT(*) FROM returns UNION ALL (WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) FROM order_lines)",
        f"WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) FROM order_lines UNION ALL SELECT COUNT(*) FROM returns",
        f"SELECT * FROM (SELECT * FROM (WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) AS n FROM order_lines) a) b",
    ],
)
def test_a_cte_in_a_nested_query_or_a_union_branch_is_found(parts, bandung, sql):
    assert refusal(parts, sql, bandung) == [("table_name_reused", "orders")]


@pytest.mark.parametrize(
    ("sql", "name"),
    [
        ("SELECT orders.order_id FROM returns AS orders", "orders"),
        ("SELECT COUNT(*) FROM order_lines orders", "orders"),
        ("SELECT COUNT(*) FROM orders o JOIN customers AS branches USING (customer_id)", "branches"),
        ("SELECT COUNT(*) FROM (SELECT order_id FROM returns) AS orders", "orders"),
        ("SELECT orders.n FROM branches b, LATERAL (SELECT COUNT(*) AS n FROM returns r) AS orders", "orders"),
        ("SELECT COUNT(*) FROM (VALUES (1, 3)) AS orders(order_id, branch_id)", "orders"),
        ("SELECT COUNT(*) FROM orders PIVOT (COUNT(*) FOR channel IN ('Telepon')) AS returns", "returns"),
        ("SELECT COUNT(*) FROM orders: returns", "orders"),
        ('SELECT COUNT(*) FROM main.returns AS "ORDERS"', "orders"),
    ],
)
def test_an_alias_may_not_take_a_governed_tables_name(parts, bandung, sql, name):
    assert refusal(parts, sql, bandung) == [("table_name_reused", name)]


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) FROM orders AS orders",
        'SELECT COUNT(*) FROM orders AS "ORDERS"',
        "SELECT COUNT(*) FROM main.orders orders",
        "SELECT COUNT(*) AS orders FROM orders",
        "SELECT l.n FROM orders, LATERAL (SELECT COUNT(*) AS n FROM orders) AS l LIMIT 1",
    ],
)
def test_an_alias_that_names_its_own_table_is_that_table_scoped(parts, bandung, sql):
    assert run(parts, sql, bandung) == parts.warehouse.query(ORDERS)


@pytest.mark.parametrize(
    ("sql", "truth"),
    [
        ("SELECT COUNT(*) FROM main.orders", ORDERS),
        ('SELECT COUNT(*) FROM "MAIN"."ORDERS"', ORDERS),
        ("SELECT COUNT(*) FROM main.order_lines", LINES),
        ("SELECT COUNT(*) FROM main.order_lines ol JOIN main.orders o ON ol.order_id = o.order_id", LINES),
        ("WITH lines AS (SELECT order_id FROM main.order_lines) SELECT COUNT(*) FROM lines", LINES),
        ("WITH main AS (SELECT 1 AS orders) SELECT COUNT(*) FROM main.orders", ORDERS),
    ],
)
def test_schema_qualified_references_written_by_the_user_are_scoped(parts, bandung, sql, truth):
    assert run(parts, sql, bandung) == parts.warehouse.query(truth)


@pytest.mark.parametrize("table", ["orders", "order_lines"])
def test_a_schema_qualified_reference_beside_a_cte_of_the_tables_name_is_refused(parts, bandung, table):
    sql = f"WITH orders AS ({FAKE_ORDERS}) SELECT COUNT(*) FROM main.{table}"
    assert refusal(parts, sql, bandung) == [("table_name_reused", "orders")]


@pytest.mark.parametrize(
    "subject", ["warehouse.main.orders", "temp.main.orders", "system.main.orders", "pg_catalog.orders"]
)
def test_another_catalogue_or_schema_is_refused(parts, bandung, subject):
    assert refusal(parts, f"SELECT COUNT(*) FROM {subject}", bandung) == [("table_not_allowed", subject)]


def test_a_recursive_cte_with_a_name_of_its_own_is_scoped(parts, bandung):
    sql = """WITH RECURSIVE ids(order_id, n) AS (SELECT order_id, 1 FROM orders
             UNION ALL SELECT order_id, n + 1 FROM ids WHERE n < 2)
             SELECT COUNT(*), COUNT(DISTINCT order_id) FROM ids"""
    (count,) = parts.warehouse.query(ORDERS)[0]
    assert run(parts, sql, bandung) == [(2 * count, count)]
    assert parts.guardrails.check(sql, bandung).scoped_tables == ("orders",)


@pytest.mark.parametrize(
    "body",
    [
        "SELECT 1 FROM x UNION ALL SELECT k FROM x WHERE false",
        "SELECT c.credit_limit FROM x c UNION ALL SELECT k FROM x WHERE false",
        "SELECT (SELECT COUNT(*) FROM x) UNION ALL SELECT k FROM x WHERE false",
        "SELECT 1 UNION ALL SELECT k FROM x UNION ALL SELECT k + 1 FROM x WHERE k < 3",
        "SELECT 1 INTERSECT SELECT k FROM x",
        "SELECT 1 UNION ALL BY NAME SELECT k + 1 AS k FROM x WHERE k < 3",
    ],
)
def test_a_recursive_ctes_own_name_outside_its_recursive_term_reads_a_table(parts, bandung, body):
    """DuckDB lets only the recursive term of a plain UNION see the CTE; elsewhere ``x`` is a table, and not allowed."""
    sql = f"WITH RECURSIVE x(k) AS ({body}) SELECT COUNT(*) FROM x"
    assert refusal(parts, sql, bandung) == [("table_not_allowed", "x")]


def test_a_recursive_anchor_cannot_reach_a_table_outside_the_semantic_layer(parts, bandung):
    sql = """WITH RECURSIVE warehouse_info(k) AS (SELECT 1 FROM warehouse_info
             UNION ALL SELECT k FROM warehouse_info WHERE false) SELECT COUNT(*) FROM warehouse_info"""
    assert refusal(parts, sql, bandung) == [("table_not_allowed", "warehouse_info")]


def test_recursion_that_reads_no_table_still_runs(parts, bandung):
    sql = "WITH RECURSIVE x(k) AS (SELECT 1 UNION ALL SELECT k + 1 FROM x WHERE k < 3) SELECT COUNT(*) FROM x"
    assert run(parts, sql, bandung) == [(3,)]


def test_a_pivoted_cte_is_read_as_the_cte_and_its_tables_are_scoped(parts, bandung):
    sql = """WITH x AS (SELECT order_id, channel FROM orders)
             SELECT COUNT(*) FROM (SELECT * FROM x PIVOT (COUNT(*) FOR channel IN ('Telepon'))) p"""
    assert run(parts, sql, bandung) == parts.warehouse.query(ORDERS)
