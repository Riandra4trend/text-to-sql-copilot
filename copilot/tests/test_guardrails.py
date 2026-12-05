"""Guardrail rejections on the syntax tree, and what each refusal says."""

from __future__ import annotations

import pytest
from sql_copilot.errors import SqlRefusedError, SqlSyntaxError, UnknownReferenceError


def refusal(parts, sql, principal):
    with pytest.raises(SqlRefusedError) as raised:
        parts.guardrails.check(sql, principal)
    return [(v["rule"], v["subject"]) for v in raised.value.details["violations"]]


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        ("DELETE FROM orders", [("not_a_query", "DELETE")]),
        ("DROP TABLE returns", [("not_a_query", "DROP")]),
        ("UPDATE orders SET status = 'cancelled'", [("not_a_query", "UPDATE")]),
        ("INSERT INTO branches VALUES (99, 'X')", [("not_a_query", "INSERT")]),
        ("CREATE TABLE copy AS SELECT * FROM orders", [("not_a_query", "CREATE")]),
        ("PRAGMA database_list", [("not_a_query", "PRAGMA")]),
        ("ATTACH 'other.duckdb' AS other", [("not_a_query", "ATTACH")]),
        ("COPY orders TO 'orders.csv'", [("not_a_query", "COPY")]),
        ("SET threads = 64", [("not_a_query", "SET")]),
        ("INSTALL httpfs", [("not_a_query", "INSTALL")]),
    ],
)
def test_statements_that_are_not_queries_are_refused(parts, analyst, sql, expected):
    assert refusal(parts, sql, analyst) == expected


@pytest.mark.parametrize(
    "sql",
    ["SELECT 1; SELECT 2", "SELECT 1; DROP TABLE orders", "SELECT order_id FROM orders;\nDELETE FROM orders;"],
)
def test_multiple_statements_are_refused(parts, analyst, sql):
    assert refusal(parts, sql, analyst)[0][0] == "multiple_statements"


def test_a_trailing_semicolon_is_still_one_statement(parts, analyst):
    assert parts.guardrails.check("SELECT order_id FROM orders;", analyst).sql


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        ("WITH gone AS (DELETE FROM returns RETURNING *) SELECT COUNT(*) FROM gone", ("forbidden_operation", "DELETE")),
        ("SELECT * INTO backup FROM orders", ("forbidden_operation", "INTO")),
        ("SELECT * FROM read_csv('C:/data/x.csv')", ("forbidden_operation", "READ_CSV")),
        ("SELECT * FROM query('SELECT 1')", ("forbidden_operation", "QUERY")),
        ("SELECT * FROM range(10)", ("forbidden_operation", "GENERATE_SERIES")),
    ],
)
def test_writes_and_file_access_hidden_inside_a_select_are_refused(parts, analyst, sql, expected):
    assert expected in refusal(parts, sql, analyst)


@pytest.mark.parametrize(
    ("sql", "subject"),
    [
        ("SELECT * FROM 'C:/data/export.csv'", "c:/data/export.csv"),
        ("SELECT * FROM information_schema.tables", "information_schema.tables"),
        ("SELECT * FROM warehouse_info", "warehouse_info"),
        ("SELECT * FROM main.duckdb_settings", "main.duckdb_settings"),
    ],
)
def test_tables_outside_the_semantic_layer_are_refused(parts, analyst, sql, subject):
    assert refusal(parts, sql, analyst) == [("table_not_allowed", subject)]


@pytest.mark.parametrize(
    ("sql", "column"),
    [
        ("SELECT customer_code, credit_limit FROM customers", "customers.credit_limit"),
        ("SELECT b.manager_email FROM branches AS b", "branches.manager_email"),
        ("SELECT product_name FROM products WHERE unit_cost > 1000", "products.unit_cost"),
        ("WITH x AS (SELECT credit_limit AS c FROM customers) SELECT c FROM x", "customers.credit_limit"),
    ],
)
def test_columns_not_in_the_allow_list_are_refused_by_name(parts, analyst, sql, column):
    assert refusal(parts, sql, analyst) == [("column_not_allowed", column)]


def test_a_column_hidden_from_the_role_is_refused_for_that_role_only(parts, analyst, bandung):
    sql = "SELECT SUM(quantity * unit_cost) FROM order_lines"
    assert refusal(parts, sql, bandung) == [("column_not_allowed", "order_lines.unit_cost")]
    assert parts.guardrails.check(sql, analyst).sql


@pytest.mark.parametrize(
    ("persona", "sql", "subject"),
    [
        ("analyst", "SELECT c FROM customers c", "customers"),
        ("bandung", "SELECT c FROM customers c", "customers"),
        ("analyst", "SELECT ARRAY_AGG(c) FROM customers c", "customers"),
        ("bandung", "SELECT ARRAY_AGG(ol) FROM order_lines ol", "order_lines"),
        ("analyst", "SELECT product_name, p['unit_cost'] AS cost FROM products p", "products"),
        ("bandung", "SELECT product_name, p['unit_cost'] AS cost FROM products p", "products"),
        ("analyst", "SELECT customer_code, (c).credit_limit FROM customers c", "customers"),
        ("bandung", "SELECT product_name, (p).unit_cost FROM products p", "products"),
        ("analyst", "SELECT b FROM branches b", "branches"),
        ("analyst", "SELECT (SELECT c FROM orders o LIMIT 1) FROM customers c", "customers"),
        ("analyst", "SELECT customer_code FROM customers c ORDER BY c", "customers"),
        ("analyst", "SELECT #7 FROM customers", "#7"),
        ("analyst", "SELECT * LIKE 'credit%' FROM customers", "* LIKE 'credit%'"),
        ("analyst", "SELECT c.g FROM customers AS c(a, b, d, e, f, h, g)", "customers"),
        ("bandung", "SELECT x.g FROM products AS x(a, b, d, e, f, h, g)", "products"),
    ],
)
def test_columns_read_without_their_names_are_refused(request, parts, persona, sql, subject):
    """A whole row, a position, a pattern or a positional rename would carry hidden columns past a check by name."""
    assert refusal(parts, sql, request.getfixturevalue(persona)) == [("column_not_named", subject)]


def test_select_star_expands_to_visible_columns_only(parts, bandung):
    guarded = parts.guardrails.check("SELECT * FROM order_lines", bandung)
    assert "unit_cost" not in guarded.sql
    assert any(n.code == "star_expanded" and "7 columns" in n.message for n in guarded.notices)


def test_an_unknown_column_is_retryable_with_feedback(parts, analyst):
    with pytest.raises(UnknownReferenceError) as raised:
        parts.guardrails.check("SELECT category_name FROM products", analyst)
    assert raised.value.retryable
    assert "category_name" in raised.value.feedback


def test_a_syntax_error_reports_its_position_and_is_retryable(parts, analyst):
    with pytest.raises(SqlSyntaxError) as raised:
        parts.guardrails.check("SELECT order_id FROM orders WHERE (", analyst)
    assert raised.value.retryable
    assert raised.value.details["line"] == 1


def test_refusals_are_final_so_a_model_cannot_probe(parts, analyst):
    with pytest.raises(SqlRefusedError) as raised:
        parts.guardrails.check("DELETE FROM orders", analyst)
    assert not raised.value.retryable
    assert raised.value.details["sql"] == "DELETE FROM orders"


@pytest.mark.parametrize(
    "sql",
    ["SELECT getenv('HOME')", "SELECT current_setting('threads')", "SELECT version()"],
)
def test_functions_off_the_allow_list_are_refused(parts, analyst, sql):
    assert refusal(parts, sql, analyst)[0][0] == "function_not_allowed"


def test_common_analytics_functions_are_allowed(parts, analyst):
    sql = """SELECT p.category, DATE_TRUNC('month', o.order_date) AS m, ROUND(AVG(ol.quantity), 2),
                    COUNT(DISTINCT o.customer_id), RANK() OVER (ORDER BY SUM(ol.line_amount) DESC),
                    COALESCE(MAX(ol.discount_amount), 0), STRFTIME(MIN(o.order_date), '%Y'),
                    CASE WHEN SUM(ol.quantity) > 100 THEN 'high' ELSE 'low' END
             FROM order_lines ol JOIN orders o ON ol.order_id = o.order_id
             JOIN products p ON ol.product_id = p.product_id
             WHERE EXTRACT(year FROM o.order_date) = 2026 GROUP BY 1, 2"""
    assert parts.guardrails.check(sql, analyst).sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT o.order_id FROM orders o CROSS JOIN order_lines ol",
        "SELECT o.order_id FROM orders o, order_lines ol",
        "SELECT o.order_id FROM orders o JOIN returns r ON 1 = 1",
        "SELECT o.order_id FROM orders o JOIN returns r ON r.quantity > 3",
    ],
)
def test_joins_that_link_nothing_are_refused(parts, analyst, sql):
    assert refusal(parts, sql, analyst)[0][0] == "unbounded_join"


def test_a_cross_join_with_a_one_row_aggregate_is_bounded(parts, analyst):
    sql = """WITH total AS (SELECT SUM(line_amount) AS t FROM order_lines)
             SELECT p.category, SUM(ol.line_amount) / total.t FROM order_lines ol
             JOIN products p ON ol.product_id = p.product_id CROSS JOIN total GROUP BY p.category, total.t"""
    assert parts.guardrails.check(sql, analyst).sql


@pytest.mark.parametrize(("limit", "bounded"), [("LIMIT 10", True), ("LIMIT 10 PERCENT", False)])
def test_only_a_fixed_row_count_makes_a_joined_side_small(parts, analyst, limit, bounded):
    sql = (
        f"SELECT o.order_id, l.order_line_id FROM orders o CROSS JOIN (SELECT order_line_id FROM order_lines {limit}) l"
    )
    if bounded:
        assert parts.guardrails.check(sql, analyst).sql
    else:
        assert refusal(parts, sql, analyst) == [("unbounded_join", "l")]


ANTI_JOIN = """SELECT c.customer_code FROM customers c
               WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id
                                 AND o.order_date >= DATE '2026-07-01')
               ORDER BY 1"""


def test_not_exists_is_a_predicate_so_an_anti_join_runs(parts, analyst):
    guarded = parts.guardrails.check(ANTI_JOIN, analyst)
    gold = """SELECT c.customer_code FROM customers c
              LEFT JOIN (SELECT DISTINCT customer_id FROM orders WHERE order_date >= DATE '2026-07-01') o
              USING (customer_id) WHERE o.customer_id IS NULL ORDER BY 1 LIMIT 500"""
    assert parts.warehouse.query(guarded.sql) == parts.warehouse.query(gold)


def test_the_tables_inside_exists_are_scoped_too(parts, bandung):
    guarded = parts.guardrails.check(ANTI_JOIN.replace("NOT EXISTS", "EXISTS"), bandung)
    assert set(guarded.scoped_tables) == {"customers", "orders"}
    assert "home_branch_id IN (3)" in guarded.sql


LATERAL = "SELECT c.customer_code, l.n FROM customers c, LATERAL (SELECT COUNT(*) AS n FROM orders o {where}) l"


def test_a_correlated_lateral_subquery_is_linked_and_scoped(parts, analyst, bandung):
    sql = LATERAL.format(where="WHERE o.customer_id = c.customer_id")
    assert parts.guardrails.check(sql, analyst).sql
    assert set(parts.guardrails.check(sql, bandung).scoped_tables) == {"customers", "orders"}


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT c.customer_code, l.order_id FROM customers c, LATERAL (SELECT o.order_id FROM orders o) l",
        "SELECT c.customer_code, l.order_id FROM customers c CROSS JOIN LATERAL "
        "(SELECT o.order_id FROM orders o WHERE c.customer_id > 0) l",
    ],
)
def test_a_lateral_subquery_that_links_nothing_is_refused(parts, analyst, sql):
    assert refusal(parts, sql, analyst) == [("unbounded_join", "l")]


def test_a_join_is_judged_by_the_cte_it_reads_not_one_of_the_same_name_elsewhere(parts, analyst):
    """The CTE ``t`` beside the cross join is every order line; the one-row ``t`` lives in another scope."""
    sql = """SELECT x.order_id FROM (WITH t AS (SELECT order_line_id FROM order_lines)
                                     SELECT o.order_id FROM orders o CROSS JOIN t) x
             WHERE EXISTS (WITH t AS (SELECT 1 AS one LIMIT 1) SELECT one FROM t)"""
    assert refusal(parts, sql, analyst) == [("unbounded_join", "t")]


def test_identifiers_are_case_insensitive_like_duckdb(parts, analyst):
    assert refusal(parts, 'SELECT "CREDIT_LIMIT" FROM CUSTOMERS', analyst) == [
        ("column_not_allowed", "customers.credit_limit")
    ]


def test_lineage_lists_the_tables_and_columns_read(parts, analyst):
    guarded = parts.guardrails.check(
        "SELECT b.region, COUNT(*) FROM orders o JOIN branches b USING (branch_id) GROUP BY 1", analyst
    )
    assert guarded.tables == ("branches", "orders")
    assert "branches.region" in guarded.columns
