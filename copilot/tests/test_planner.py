"""Planner outputs: what a question compiles to, and why a question is handed over instead."""

from __future__ import annotations

from datetime import date

import pytest
from sql_copilot.nlp.normalise import normalise
from sql_copilot.planner.plan import Handover, Plan


def plan_of(parts, question: str) -> Plan | Handover:
    return parts.planner.plan(normalise(question, parts.layer.language, parts.vocabulary.words))


def test_the_hero_question(parts):
    plan = plan_of(parts, "Berapa penjualan bersih per cabang bulan lalu?")
    assert isinstance(plan, Plan)
    assert plan.measures == ("net_revenue",)
    assert plan.dimensions == ("branch",)
    assert (plan.period.start, plan.period.end) == (date(2026, 9, 1), date(2026, 9, 30))
    assert plan.language == "id"
    assert not plan.ranked


def test_english_reaches_the_same_plan(parts):
    indonesian = plan_of(parts, "Berapa penjualan bersih per cabang bulan lalu?")
    english = plan_of(parts, "What was net revenue by branch last month?")
    assert english.model_dump(exclude={"language", "terms"}) == indonesian.model_dump(exclude={"language", "terms"})


@pytest.mark.parametrize(
    ("question", "measures", "dimensions", "grain"),
    [
        ("Tren penjualan bersih per bulan tahun ini", ("net_revenue",), (), "month"),
        ("Jumlah pesanan per kanal penjualan tahun lalu", ("order_count",), ("channel",), None),
        ("Rata2 nilai pesanan per segmen pelanggan tahun 2025", ("average_order_value",), ("customer_segment",), None),
        ("Retur per alasan retur kuartal ini", ("returns_amount",), ("return_reason",), None),
        ("Penjualan kotor harian 7 hari terakhir", ("gross_sales",), (), "day"),
        ("Gross sales and returns by region", ("gross_sales", "returns_amount"), ("region",), None),
    ],
)
def test_measures_dimensions_and_grains(parts, question, measures, dimensions, grain):
    plan = plan_of(parts, question)
    assert (plan.measures, plan.dimensions, plan.grain) == (measures, dimensions, grain)


def test_a_dimension_word_before_its_member_is_a_filter_label(parts):
    plan = plan_of(parts, "Penjualan kategori minuman per cabang bulan lalu")
    assert plan.dimensions == ("branch",)
    assert [(f.dimension, f.values) for f in plan.filters] == [("category", ("Minuman",))]


def test_several_members_of_one_dimension_are_one_filter(parts):
    plan = plan_of(parts, "Penjualan kotor Cabang Denpasar dan Cabang Balikpapan bulan lalu")
    assert [(f.dimension, f.values) for f in plan.filters] == [("branch", ("Cabang Denpasar", "Cabang Balikpapan"))]


@pytest.mark.parametrize(
    ("question", "direction", "top_n"),
    [
        ("5 cabang dengan penjualan bersih tertinggi tahun ini", "desc", 5),
        ("Top 3 products by units sold last month", "desc", 3),
        ("Which branch had the lowest net revenue last month?", "asc", 1),
        ("5 produk terlaris bulan lalu", "desc", 5),
        ("lima besar kategori menurut unit terjual", "desc", 5),
    ],
)
def test_ranking(parts, question, direction, top_n):
    plan = plan_of(parts, question)
    assert (plan.direction, plan.top_n, plan.ranked) == (direction, top_n, True)


def test_best_selling_implies_units_sold(parts):
    assert plan_of(parts, "produk terlaris bulan lalu").measures == ("units_sold",)


@pytest.mark.parametrize(
    ("question", "reason", "words"),
    [
        ("Kategori apa yang paling banyak diretur kecuali minuman?", "negation", ("kecuali",)),
        ("Penjualan bersih bulan ini dibandingkan bulan lalu", "comparison", ("dibandingkan",)),
        ("Kontribusi tiap kategori terhadap penjualan kotor", "share", ("kontribusi",)),
        ("Berapa rata-rata penjualan harian?", "average_over_time", ("rata-rata",)),
        ("Penjualan bersih untuk pelanggan yang belum memesan", "unknown_words", ("belum", "memesan")),
        ("Tampilkan per cabang bulan lalu", "no_measure", ()),
        ("Penjualan bersih per alasan retur", "dimension_not_applicable", ("Return reason", "Net revenue")),
        ("penjualan bersih bulan ini dan bulan lalu", "comparison", ("this month", "last month")),
    ],
)
def test_handovers_name_their_reason(parts, question, reason, words):
    handover = plan_of(parts, question)
    assert isinstance(handover, Handover)
    assert (handover.reason, handover.words) == (reason, words)


def test_segmentation_explains_every_word_where_greedy_matching_did_not(parts):
    plan = plan_of(parts, "Berapa jumlah unit diretur per kategori bulan lalu?")
    assert isinstance(plan, Plan)
    assert plan.measures == ("returned_units",)
    plan = plan_of(parts, "Jumlah pelanggan aktif per kanal penjualan minggu lalu")
    assert plan.measures == ("active_customers",)


def test_customers_qualifying_a_segment_is_not_a_second_measure(parts):
    plan = plan_of(parts, "Gross sales for Horeka customers this year")
    assert plan.measures == ("gross_sales",)
    assert plan.filters[0].values == ("Horeka",)


def test_matched_terms_are_kept_for_the_trace(parts):
    kinds = [term.kind for term in plan_of(parts, "Penjualan bersih Cabang Bandung bulan lalu").terms]
    assert kinds == ["measure", "member", "period"]
