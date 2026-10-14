"""Answers: number formats in both languages, chart suggestions and headlines."""

from __future__ import annotations

from datetime import date

import pytest
from sql_copilot.answer.chart import suggest_chart
from sql_copilot.answer.format import bucket, bucket_end, measure_value, percent, rupiah
from sql_copilot.answer.model import AnswerColumn
from sql_copilot.answer.narrative import headline

BRANCH = AnswerColumn(name="branch", label="Cabang", kind="text", role="dimension")
NET = AnswerColumn(name="net_revenue", label="Penjualan bersih", kind="number", format="idr", role="measure")
MONTH = AnswerColumn(name="month", label="Bulan", kind="date", role="grain")
MONTH_EN = MONTH.model_copy(update={"label": "Month"})


@pytest.mark.parametrize(
    ("value", "language", "text"),
    [
        (452_267_393, "id", "Rp 452,3 juta"),
        (452_267_393, "en", "Rp 452.3 million"),
        (3_292_588_890, "id", "Rp 3,29 miliar"),
        (3_292_588_890, "en", "Rp 3.29 billion"),
        (625_774, "id", "Rp 625.774"),
        (625_774, "en", "Rp 625,774"),
        (-1_500_000, "id", "-Rp 1,50 juta"),
    ],
)
def test_rupiah(value, language, text):
    assert rupiah(value, language) == text


def test_percent_counts_and_missing_values():
    assert percent(0.014812, "id") == "1,48%"
    assert percent(0.014812, "en") == "1.48%"
    assert measure_value(5543, "count", "id") == "5.543"
    assert measure_value(None, "idr", "en") == "-"


def test_buckets_and_their_last_day():
    assert bucket("2026-09-01", "month", "id") == "Sep 2026"
    assert bucket("2026-08-01", "month", "id") == "Agu 2026"
    assert bucket("2026-07-01", "quarter", "en") == "Q3 2026"
    assert bucket("2026-09-07", "week", "en") == "week of 7 Sep 2026"
    assert bucket_end("2026-10-01", "month") == date(2026, 10, 31)
    assert bucket_end("2026-12-28", "week") == date(2027, 1, 3)
    assert bucket_end("2026-10-01", "quarter") == date(2026, 12, 31)


def test_one_total_is_a_kpi():
    chart = suggest_chart([NET], [(1.0,)])
    assert (chart.kind, chart.y) == ("kpi", ("net_revenue",))


def test_a_category_against_a_measure_is_a_bar_chart():
    chart = suggest_chart([BRANCH, NET], [("A", 1.0), ("B", 2.0)])
    assert (chart.kind, chart.x, chart.y) == ("bar", "branch", ("net_revenue",))


def test_dates_make_a_line_split_by_a_short_category():
    chart = suggest_chart([MONTH, BRANCH, NET], [("2026-01-01", "A", 1.0), ("2026-02-01", "B", 2.0)])
    assert (chart.kind, chart.x, chart.series) == ("line", "month", "branch")


def test_too_many_series_or_dimensions_fall_back_to_a_table():
    many = [("2026-01-01", f"B{i}", 1.0) for i in range(8)]
    assert suggest_chart([MONTH, BRANCH, NET], many).kind == "table"
    two_texts = [AnswerColumn(name="a", label="a", kind="text"), BRANCH, NET]
    assert suggest_chart(two_texts, [("x", "y", 1.0)]).kind == "table"
    assert suggest_chart([BRANCH], [("x",)]).kind == "table"


def test_the_leader_is_the_largest_value_whatever_the_row_order():
    rows = [("Cabang A", 10.0), ("Cabang B", 30_000_000.0), ("Cabang C", 20_000_000.0)]
    chart = suggest_chart([BRANCH, NET], rows)
    assert headline([BRANCH, NET], rows, chart, False, "en", None) == (
        "Cabang B leads with Rp 30.0 million, followed by Cabang C (Rp 20.0 million)."
    )
    assert headline([BRANCH, NET], rows, chart, True, "id", None) == (
        "Cabang A terendah dengan Rp 10, disusul Cabang C (Rp 20,0 juta)."
    )


def test_a_trend_headline_compares_the_last_full_bucket():
    rows = [("2026-08-01", 3_400_000_000.0), ("2026-09-01", 3_300_000_000.0), ("2026-10-01", 1_200_000_000.0)]
    chart = suggest_chart([MONTH, NET], rows)
    text = headline([MONTH_EN, NET], rows, chart, False, "en", "month", date(2026, 10, 13))
    assert text == "Latest full month (Sep 2026): Rp 3.30 billion, down 2.94% from Aug 2026."
    complete = headline([MONTH, NET], rows[:2], chart, False, "id", "month", date(2026, 10, 13))
    assert complete == "Bulan terakhir (Sep 2026): Rp 3,30 miliar, turun 2,94% dari Agu 2026."


def test_no_rows_and_a_null_total_say_so_plainly():
    assert headline([NET], [], suggest_chart([NET], []), False, "en", None).startswith("No rows matched")
    assert headline([NET], [(None,)], suggest_chart([NET], [(None,)]), False, "en", None).startswith("No rows matched")
