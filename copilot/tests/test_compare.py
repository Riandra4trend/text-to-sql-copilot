"""The execution-accuracy calculation itself: when two results count as the same answer."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sql_copilot.evaluation.compare import results_match


def test_identical_results_match():
    assert results_match([("A", 1)], [("A", 1)])


def test_row_order_is_ignored_unless_the_question_asks_for_it():
    gold = [("A", 1), ("B", 2)]
    swapped = [("B", 2), ("A", 1)]
    assert results_match(gold, swapped)
    assert not results_match(gold, swapped, ordered=True)
    assert results_match(gold, gold, ordered=True)


def test_column_order_and_names_are_not_part_of_the_answer():
    assert results_match([("Cabang A", 10.5)], [(10.5, "Cabang A")])


def test_a_decimal_sum_and_a_double_agree_within_tolerance():
    assert results_match([(Decimal("3292588890.00"),)], [(3292588890.0000005,)])
    assert results_match([(1.004,)], [(1.0,)])
    assert not results_match([(1.02,)], [(1.0,)])


def test_dates_compare_with_their_iso_form():
    assert results_match([(date(2026, 9, 1), 5)], [("2026-09-01", 5)])


def test_a_missing_or_extra_row_fails():
    assert not results_match([("A", 1), ("B", 2)], [("A", 1)])
    assert not results_match([("A", 1)], [("A", 1), ("A", 1)])


def test_duplicates_are_counted_as_a_multiset():
    assert not results_match([("A", 1), ("A", 1), ("B", 2)], [("A", 1), ("B", 2), ("B", 2)])
    assert results_match([("A", 1), ("A", 1), ("B", 2)], [("B", 2), ("A", 1), ("A", 1)])


def test_an_extra_column_fails():
    assert not results_match([("A", 1)], [("A", 1, 0)])


def test_nulls_only_match_nulls():
    assert results_match([("A", None)], [(None, "A")])
    assert not results_match([("A", None)], [("A", 0)])


def test_two_empty_results_match():
    assert results_match([], [])


def test_a_wrong_value_in_any_row_fails():
    gold = [("A", 100.0), ("B", 200.0), ("C", 300.0)]
    assert not results_match(gold, [("A", 100.0), ("B", 200.0), ("C", 301.0)])


def test_a_permutation_must_hold_for_every_row():
    gold = [(1, 2), (3, 4)]
    assert not results_match(gold, [(1, 2), (4, 3)])
