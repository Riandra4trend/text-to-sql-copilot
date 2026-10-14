"""Semantic compilation: plans become SQL with governed definitions, drill-across and literal values."""

from __future__ import annotations

from datetime import date

import pytest
import sqlglot
from sql_copilot.planner.compiler import Compiler
from sql_copilot.planner.periods import DateRange
from sql_copilot.planner.plan import MemberFilter, Plan

SEPTEMBER = DateRange(
    start=date(2026, 9, 1), end=date(2026, 9, 30), label_en="September 2026", label_id="September 2026"
)


def compile_sql(layer, **fields) -> str:
    return Compiler(layer).compile(Plan(language="en", **fields)).sql


def rows(parts, sql):
    return parts.warehouse.query(sql)


def test_net_revenue_aggregates_each_fact_before_joining(layer):
    sql = compile_sql(layer, measures=("net_revenue",), dimensions=("branch",), period=SEPTEMBER)
    tree = sqlglot.parse_one(sql, read="duckdb")
    assert [cte.alias for cte in tree.find_all(sqlglot.exp.CTE)] == ["order_lines_totals", "returns_totals"]
    assert "FULL OUTER JOIN returns_totals" in sql
    assert "COALESCE(order_lines_totals.gross_sales, 0) - COALESCE(returns_totals.returns_amount, 0)" in sql
    assert "o.order_date BETWEEN" in sql
    assert "r.return_date BETWEEN" in sql
    assert "o.status = 'completed'" in sql


def test_drill_across_keeps_a_branch_without_returns(layer, parts):
    sql = compile_sql(layer, measures=("net_revenue",), dimensions=("branch",), period=SEPTEMBER)
    result = dict(rows(parts, sql))
    gross = dict(rows(parts, compile_sql(layer, measures=("gross_sales",), dimensions=("branch",), period=SEPTEMBER)))
    assert len(result) == 12
    assert result["Cabang Jayapura"] == gross["Cabang Jayapura"]


def test_a_naive_join_of_lines_and_returns_would_have_dropped_jayapura(parts):
    naive = """SELECT b.branch_name, SUM(ol.line_amount) - SUM(r.refund_amount)
               FROM order_lines ol JOIN orders o USING (order_id) JOIN branches b USING (branch_id)
               JOIN returns r ON r.order_line_id = ol.order_line_id
               WHERE o.order_date BETWEEN DATE '2026-09-01' AND DATE '2026-09-30' GROUP BY 1"""
    assert "Cabang Jayapura" not in {name for name, _ in rows(parts, naive)}


def test_a_ratio_divides_by_nullif(layer):
    sql = compile_sql(layer, measures=("average_order_value",), dimensions=("customer_segment",))
    assert "SUM(ol.line_amount) / NULLIF(COUNT(DISTINCT ol.order_id), 0)" in sql
    assert "JOIN customers AS c" in sql
    assert "WITH" not in sql


def test_grand_totals_from_two_facts_use_a_bounded_cross_join(layer, parts, copilot, analyst):
    sql = compile_sql(layer, measures=("net_revenue",), period=SEPTEMBER)
    assert "CROSS JOIN returns_totals" in sql
    guarded = parts.guardrails.check(sql, analyst)
    assert guarded.sql
    assert len(rows(parts, sql)) == 1


def test_member_values_enter_as_escaped_literals(layer):
    sql = compile_sql(
        layer,
        measures=("gross_sales",),
        filters=(MemberFilter(dimension="branch", values=("Cabang O'Hara'); DROP TABLE orders; --",)),),
    )
    tree = sqlglot.parse_one(sql, read="duckdb")
    assert len(sqlglot.parse(sql, read="duckdb")) == 1
    literals = [lit.this for lit in tree.find_all(sqlglot.exp.Literal) if lit.is_string]
    assert "Cabang O'Hara'); DROP TABLE orders; --" in literals


def test_month_grain_truncates_each_fact_on_its_own_date(layer):
    sql = compile_sql(layer, measures=("net_revenue",), grain="month")
    assert "DATE_TRUNC('MONTH', o.order_date)" in sql
    assert "DATE_TRUNC('MONTH', r.return_date)" in sql
    assert sql.rstrip().endswith("ORDER BY\n  month")


def test_ranking_orders_by_the_measure_and_limits(layer):
    sql = compile_sql(layer, measures=("units_sold",), dimensions=("product",), direction="desc", top_n=5)
    assert "ORDER BY\n  units_sold DESC" in sql
    assert sql.rstrip().endswith("LIMIT 5")


def test_three_dimensions_join_each_table_once(layer):
    sql = compile_sql(layer, measures=("gross_sales",), dimensions=("branch", "category", "customer_segment"))
    assert sql.count("JOIN orders AS o") == 1
    assert sql.count("JOIN branches AS b") == 1
    assert sql.count("JOIN products AS p") == 1


def test_active_customers_reads_the_joined_order_header(layer):
    assert "COUNT(DISTINCT o.customer_id)" in compile_sql(layer, measures=("active_customers",))


@pytest.mark.parametrize("measure", ["net_revenue", "return_rate", "gross_profit", "returned_units", "order_count"])
def test_every_measure_compiles_and_runs(layer, parts, measure):
    sql = compile_sql(layer, measures=(measure,), dimensions=("region",), period=SEPTEMBER)
    assert len(rows(parts, sql)) >= 5


def test_outputs_carry_roles_and_formats(layer):
    compiled = Compiler(layer).compile(
        Plan(language="en", measures=("return_rate",), dimensions=("branch",), grain="month")
    )
    assert [(c.name, c.role, c.format) for c in compiled.outputs] == [
        ("branch", "dimension", None),
        ("month", "grain", None),
        ("return_rate", "measure", "percent"),
    ]
