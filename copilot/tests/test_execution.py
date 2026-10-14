"""The cost guard, the timed executor and the result cache."""

from __future__ import annotations

import pytest
from sql_copilot.errors import QueryFailedError, QueryTimeoutError, QueryTooExpensiveError
from sql_copilot.execution.cache import ResultCache
from sql_copilot.execution.executor import Executor, column_kind
from sql_copilot.guardrails.cost import estimate, peak_rows

PLAN = [
    {
        "name": "HASH_GROUP_BY",
        "extra_info": {"Estimated Cardinality": "12"},
        "children": [
            {
                "name": "HASH_JOIN",
                "extra_info": {"Estimated Cardinality": "40000"},
                "children": [{"name": "SEQ_SCAN", "extra_info": {"Estimated Cardinality": "52000"}, "children": []}],
            },
        ],
    }
]


def test_peak_rows_is_the_largest_estimate_in_the_plan():
    assert peak_rows(PLAN) == 52000
    assert peak_rows([]) == 0


def test_a_fan_out_join_is_priced_and_refused(parts, analyst):
    guarded = parts.guardrails.check(
        "SELECT COUNT(*) FROM order_lines ol JOIN returns r ON ol.product_id = r.product_id", analyst
    )
    cursor = parts.warehouse.cursor()
    try:
        with pytest.raises(QueryTooExpensiveError) as raised:
            estimate(cursor, guarded.sql, 5_000_000)
    finally:
        cursor.close()
    assert raised.value.details["peak_rows"] > 5_000_000


def test_an_ordinary_query_is_within_budget(parts, analyst):
    guarded = parts.guardrails.check("SELECT branch_id, COUNT(*) FROM orders GROUP BY 1", analyst)
    cursor = parts.warehouse.cursor()
    try:
        cost, notice = estimate(cursor, guarded.sql, 5_000_000)
    finally:
        cursor.close()
    assert 0 < cost.peak_rows < 100_000
    assert notice.code == "cost_checked"


def test_a_slow_query_is_interrupted_at_the_timeout(parts):
    executor = Executor(parts.warehouse, timeout_s=0.3, max_rows=10)
    with pytest.raises(QueryTimeoutError):
        executor.run("SELECT COUNT(*) FROM range(5000000000) AS t(x) WHERE x % 7 = 3")
    assert executor.run("SELECT 42").rows == ((42,),)


def test_a_database_error_is_retryable_and_keeps_its_text_for_the_model_only(parts):
    executor = Executor(parts.warehouse, timeout_s=5, max_rows=10)
    with pytest.raises(QueryFailedError) as raised:
        executor.run("SELECT CAST('abc' AS INTEGER)")
    assert raised.value.retryable
    assert "abc" in raised.value.feedback
    assert raised.value.details == {"stage": "execute"}


def test_rows_are_typed_and_json_ready(parts):
    executor = Executor(parts.warehouse, timeout_s=5, max_rows=10)
    result = executor.run(
        "SELECT DATE '2026-09-01' AS d, SUM(line_amount) AS s, 'x' AS t, COUNT(*) AS n FROM order_lines"
    )
    assert [c.kind for c in result.columns] == ["date", "number", "text", "number"]
    day, amount, text, count = result.rows[0]
    assert (day, text, isinstance(amount, float), isinstance(count, int)) == ("2026-09-01", "x", True, True)


def test_results_beyond_the_cap_are_flagged(parts):
    result = Executor(parts.warehouse, timeout_s=5, max_rows=3).run("SELECT order_id FROM orders LIMIT 10")
    assert len(result.rows) == 3
    assert result.truncated


def test_the_cache_returns_the_same_rows_and_marks_the_hit(parts):
    cache = ResultCache(size=4)
    executor = Executor(parts.warehouse, timeout_s=5, max_rows=10, cache=cache)
    first = executor.run("SELECT COUNT(*) FROM orders")
    second = executor.run("SELECT COUNT(*) FROM orders")
    assert (first.cached, second.cached, first.rows == second.rows) == (False, True, True)
    assert (cache.hits, cache.misses) == (1, 1)


def test_the_cache_evicts_the_least_recently_used_entry(parts):
    cache = ResultCache(size=2)
    executor = Executor(parts.warehouse, timeout_s=5, max_rows=10, cache=cache)
    for sql in ("SELECT 1", "SELECT 2", "SELECT 1", "SELECT 3"):
        executor.run(sql)
    assert len(cache) == 2
    assert executor.run("SELECT 1").cached
    assert not executor.run("SELECT 2").cached


def test_two_scopes_never_share_a_cache_entry(copilot, analyst, bandung):
    question = "Jumlah pesanan per kanal penjualan bulan lalu"
    everyone = copilot.ask(question, analyst)
    scoped = copilot.ask(question, bandung)
    assert scoped.rows != everyone.rows
    assert copilot.ask(question, bandung).cached


@pytest.mark.parametrize(
    ("type_name", "kind"),
    [
        ("DECIMAL(38,2)", "number"),
        ("BIGINT", "number"),
        ("DOUBLE", "number"),
        ("DATE", "date"),
        ("TIMESTAMP", "timestamp"),
        ("VARCHAR", "text"),
        ("BOOLEAN", "boolean"),
    ],
)
def test_column_kinds(type_name, kind):
    assert column_kind(type_name) == kind
