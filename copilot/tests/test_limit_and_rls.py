"""The mandatory LIMIT and the relation rewrite (visible columns, row scope), judged on SQL and on rows."""

from __future__ import annotations

import pytest
import sqlglot
from sql_copilot.access import Principal
from sql_copilot.guardrails.limit import enforce_limit
from sql_copilot.guardrails.rls import secure_relations
from sqlglot.optimizer.qualify import qualify

CAP = 500


def limit_of(sql: str) -> str | None:
    limit = sqlglot.parse_one(sql, read="duckdb").args.get("limit")
    return limit.sql(dialect="duckdb") if limit is not None else None


def check(parts, sql, principal):
    return parts.guardrails.check(sql, principal)


def test_a_missing_limit_is_added_with_a_notice(parts, analyst):
    guarded = check(parts, "SELECT order_id FROM orders", analyst)
    assert limit_of(guarded.sql) == f"LIMIT {CAP}"
    assert [n.code for n in guarded.notices] == ["limit_added"]
    assert guarded.injected == (f"LIMIT {CAP}",)


def test_a_limit_above_the_cap_is_lowered(parts, analyst):
    guarded = check(parts, "SELECT order_id FROM orders LIMIT 100000", analyst)
    assert limit_of(guarded.sql) == f"LIMIT {CAP}"
    assert "100000" in guarded.notices[0].message


def test_a_limit_within_the_cap_is_kept_without_a_notice(parts, analyst):
    guarded = check(parts, "SELECT order_id FROM orders LIMIT 20", analyst)
    assert limit_of(guarded.sql) == "LIMIT 20"
    assert guarded.notices == ()


def test_a_union_is_capped_as_a_whole(parts, analyst):
    guarded = check(parts, "SELECT order_id FROM orders UNION ALL SELECT order_id FROM returns", analyst)
    tree = sqlglot.parse_one(guarded.sql, read="duckdb")
    assert isinstance(tree, sqlglot.exp.Union)
    assert tree.args["limit"].sql(dialect="duckdb") == f"LIMIT {CAP}"


def test_a_non_literal_limit_is_replaced():
    tree, notice, _ = enforce_limit(sqlglot.parse_one("SELECT 1 LIMIT (SELECT 5)", read="duckdb"), CAP)
    assert limit_of(tree.sql(dialect="duckdb")) == f"LIMIT {CAP}"
    assert notice is not None


@pytest.mark.parametrize(
    ("clause", "requested"),
    [
        ("LIMIT 50 PERCENT", "50 PERCENT"),
        ("FETCH FIRST 10 PERCENT ROWS ONLY", "10 PERCENT"),
        ("FETCH FIRST 10 ROWS WITH TIES", "10 WITH TIES"),
    ],
)
def test_a_limit_that_is_not_a_fixed_row_count_is_replaced_by_the_cap(parts, analyst, clause, requested):
    guarded = check(parts, f"SELECT order_id FROM orders ORDER BY order_date {clause}", analyst)
    assert limit_of(guarded.sql) == f"LIMIT {CAP}"
    assert [n.code for n in guarded.notices] == ["limit_lowered"]
    assert f"LIMIT {requested} was replaced" in guarded.notices[0].message


def test_fetch_first_counts_as_a_limit():
    tree, notice, _ = enforce_limit(sqlglot.parse_one("SELECT 1 FETCH FIRST 10 ROWS ONLY", read="duckdb"), CAP)
    assert notice is None
    assert "10" in tree.sql(dialect="duckdb")


def test_an_analyst_query_is_projected_but_not_filtered(parts, analyst):
    guarded = check(parts, "SELECT order_id FROM orders", analyst)
    assert guarded.scoped_tables == ()
    assert "IN (" not in guarded.sql
    subquery = sqlglot.parse_one(guarded.sql, read="duckdb").find(sqlglot.exp.Subquery)
    assert subquery.this.sql(dialect="duckdb") == "SELECT order_id FROM main.orders"


def test_every_table_holds_only_the_visible_columns_the_query_uses_for_every_role(parts, analyst, bandung):
    sql = "SELECT p.product_name, SUM(ol.quantity) FROM order_lines ol JOIN products p USING (product_id) GROUP BY 1"
    for principal in (analyst, bandung):
        tree = sqlglot.parse_one(check(parts, sql, principal).sql, read="duckdb")
        inner = {s.alias: [c.name for c in s.this.expressions] for s in tree.find_all(sqlglot.exp.Subquery) if s.alias}
        assert inner == {"ol": ["product_id", "quantity"], "p": ["product_id", "product_name"]}


def test_a_whole_row_that_slipped_past_the_checks_still_holds_no_hidden_column(parts, analyst):
    """The second line of defence: even a read the column checks missed sees only what the rewrite projects."""
    visible = parts.layer.column_types("analyst")
    tree = qualify(
        sqlglot.parse_one("SELECT c FROM customers c LIMIT 1", read="duckdb"), schema=visible, dialect="duckdb"
    )
    assert tree.find(sqlglot.exp.TableColumn) is not None
    names = {name: tuple(columns) for name, columns in visible.items()}
    secured, _, _ = secure_relations(tree, parts.layer, analyst, names)
    row = parts.warehouse.query(secured.sql(dialect="duckdb"))[0][0]
    assert set(row) == {"customer_id"}


def test_a_protected_table_becomes_a_filtered_subquery_under_the_same_alias(parts, bandung):
    guarded = check(parts, "SELECT o.order_number FROM orders AS o", bandung)
    tree = sqlglot.parse_one(guarded.sql, read="duckdb")
    subquery = tree.find(sqlglot.exp.Subquery)
    assert subquery.alias == "o"
    assert subquery.this.sql(dialect="duckdb") == "SELECT order_number FROM main.orders WHERE branch_id IN (3)"
    assert guarded.injected[0] == "branch_id IN (3)"


def test_every_reference_is_rewritten_in_self_joins_subqueries_and_unions(parts, bandung):
    sql = """SELECT a.order_id FROM orders a JOIN orders b ON a.customer_id = b.customer_id
             WHERE a.order_id IN (SELECT order_id FROM returns)
             UNION ALL SELECT order_id FROM orders"""
    guarded = check(parts, sql, bandung)
    assert guarded.sql.count("branch_id IN (3)") == 4
    assert set(guarded.scoped_tables) == {"orders", "returns"}


def test_every_table_the_rewrite_names_is_schema_qualified(parts, bandung):
    """No CTE or alias can capture ``main.orders``, so each injected reference reads the warehouse table."""
    sql = """WITH lines AS (SELECT order_id, line_amount FROM order_lines)
             SELECT c.segment, SUM(l.line_amount) FROM lines l JOIN orders o ON l.order_id = o.order_id
             JOIN customers c ON o.customer_id = c.customer_id
             WHERE o.order_id NOT IN (SELECT order_id FROM returns) GROUP BY 1"""
    tree = sqlglot.parse_one(check(parts, sql, bandung).sql, read="duckdb")
    tables = [(table.db, table.name) for table in tree.find_all(sqlglot.exp.Table) if table.name != "lines"]
    assert sorted(tables) == [
        ("main", "customers"),
        ("main", "order_lines"),
        ("main", "orders"),
        ("main", "orders"),
        ("main", "returns"),
    ]


def test_a_left_join_stays_a_left_join(parts, bandung):
    guarded = check(
        parts,
        "SELECT b.branch_name, o.order_id FROM branches b LEFT JOIN orders o ON o.branch_id = b.branch_id",
        bandung,
    )
    assert "LEFT JOIN (" in guarded.sql


def test_order_lines_are_scoped_through_their_order(parts, bandung):
    guarded = check(parts, "SELECT SUM(line_amount) FROM order_lines", bandung)
    keys = sqlglot.parse_one(guarded.sql, read="duckdb").find(sqlglot.exp.In).args["query"].this
    assert keys.sql(dialect="duckdb") == "SELECT order_id FROM main.orders WHERE branch_id IN (3)"
    scoped = parts.warehouse.query(guarded.sql)[0][0]
    expected = parts.warehouse.query(
        "SELECT SUM(line_amount) FROM order_lines JOIN orders USING (order_id) WHERE branch_id = 3"
    )[0][0]
    assert scoped == expected


def test_a_scoped_user_sees_only_their_branches(parts, personas):
    east = personas.principal("manajer-wilayah-timur")
    guarded = check(parts, "SELECT DISTINCT branch_name FROM branches ORDER BY 1", east)
    names = [row[0] for row in parts.warehouse.query(guarded.sql)]
    assert names == ["Cabang Balikpapan", "Cabang Denpasar", "Cabang Jayapura", "Cabang Makassar"]


def test_customers_are_scoped_by_home_branch(parts, bandung):
    guarded = check(parts, "SELECT COUNT(*) FROM customers", bandung)
    assert "home_branch_id IN (3)" in guarded.sql
    assert parts.warehouse.query(guarded.sql)[0][0] < 200


def test_an_empty_scope_returns_nothing(parts):
    nobody = Principal(user_id="x", role="branch_manager", branch_ids=(), scope_label="none")
    guarded = check(parts, "SELECT COUNT(*) FROM orders", nobody)
    assert sqlglot.parse_one(guarded.sql, read="duckdb").find(sqlglot.exp.Boolean).this is False
    assert parts.warehouse.query(guarded.sql)[0][0] == 0


def test_unprotected_tables_are_left_alone(parts, bandung):
    guarded = check(parts, "SELECT category FROM products", bandung)
    assert guarded.scoped_tables == ()


def test_the_scoped_subquery_projects_only_columns_the_query_uses(parts, bandung):
    guarded = check(parts, "SELECT o.channel FROM orders o", bandung)
    assert "SELECT\n    channel\n  FROM main.orders" in guarded.sql


def test_a_pivot_and_a_sample_survive_the_rewrite_under_row_scope(parts, bandung):
    pivot = check(parts, "SELECT * FROM orders PIVOT (COUNT(*) FOR channel IN ('Telepon'))", bandung)
    assert {row[2] for row in parts.warehouse.query(pivot.sql)} == {3}
    sample = check(parts, "SELECT COUNT(*) FROM orders TABLESAMPLE 10 PERCENT", bandung)
    assert "FROM main.orders TABLESAMPLE" in sample.sql
    assert "branch_id IN (3)" in sample.sql
