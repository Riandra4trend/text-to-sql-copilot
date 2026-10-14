"""Periods resolve against the as-of date (the first day without data): 14 October 2026 in the demo."""

from __future__ import annotations

from datetime import date

import pytest
from sql_copilot.nlp.normalise import tokenize
from sql_copilot.planner.periods import ExplicitParser, resolve_relative

AS_OF = date(2026, 10, 14)


@pytest.mark.parametrize(
    ("name", "start", "end"),
    [
        ("today", date(2026, 10, 14), date(2026, 10, 14)),
        ("yesterday", date(2026, 10, 13), date(2026, 10, 13)),
        ("this_week", date(2026, 10, 12), date(2026, 10, 13)),
        ("last_week", date(2026, 10, 5), date(2026, 10, 11)),
        ("this_month", date(2026, 10, 1), date(2026, 10, 13)),
        ("last_month", date(2026, 9, 1), date(2026, 9, 30)),
        ("this_quarter", date(2026, 10, 1), date(2026, 10, 13)),
        ("last_quarter", date(2026, 7, 1), date(2026, 9, 30)),
        ("this_year", date(2026, 1, 1), date(2026, 10, 13)),
        ("last_year", date(2025, 1, 1), date(2025, 12, 31)),
        ("last_7_days", date(2026, 10, 7), date(2026, 10, 13)),
        ("last_30_days", date(2026, 9, 14), date(2026, 10, 13)),
        ("last_12_months", date(2025, 10, 1), date(2026, 9, 30)),
    ],
)
def test_relative_periods(name, start, end):
    period = resolve_relative(name, AS_OF, name, name)
    assert (period.start, period.end) == (start, end)


def test_last_month_in_january_is_december_of_the_previous_year():
    period = resolve_relative("last_month", date(2027, 1, 10), "", "")
    assert (period.start, period.end) == (date(2026, 12, 1), date(2026, 12, 31))


@pytest.fixture
def parser(layer):
    return ExplicitParser(layer.time, AS_OF)


@pytest.mark.parametrize(
    ("text", "start", "end", "label"),
    [
        ("penjualan bulan september 2026", date(2026, 9, 1), date(2026, 9, 30), "September 2026"),
        ("penjualan agustus", date(2026, 8, 1), date(2026, 8, 31), "August 2026"),
        ("penjualan november", date(2025, 11, 1), date(2025, 11, 30), "November 2025"),
        ("tanggal 1 september 2026", date(2026, 9, 1), date(2026, 9, 1), "1 September 2026"),
        ("pada 2026-09-15", date(2026, 9, 15), date(2026, 9, 15), "2026-09-15"),
        ("q3 2026", date(2026, 7, 1), date(2026, 9, 30), "Q3 2026"),
        ("kuartal iv", date(2026, 10, 1), date(2026, 12, 31), "Q4 2026"),
        ("triwulan 1", date(2026, 1, 1), date(2026, 3, 31), "Q1 2026"),
        ("tahun 2025", date(2025, 1, 1), date(2025, 12, 31), "2025"),
        ("januari sampai maret 2025", date(2025, 1, 1), date(2025, 3, 31), "January 2025 to March 2025"),
    ],
)
def test_explicit_periods(parser, text, start, end, label):
    spans = parser.find(tokenize(text))
    assert len(spans) == 1
    assert (spans[0].period.start, spans[0].period.end, spans[0].period.label_en) == (start, end, label)


def test_period_prefixes_are_consumed_with_the_period(parser):
    tokens = tokenize("penjualan bulan september 2026")
    span = parser.find(tokens)[0]
    assert tokens[span.start_index : span.end_index + 1] == ["bulan", "september", "2026"]


def test_small_numbers_are_not_years(parser):
    assert parser.find(tokenize("5 cabang teratas")) == []
