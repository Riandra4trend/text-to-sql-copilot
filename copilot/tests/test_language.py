"""Normalisation, BM25 and retrieval of the schema slice."""

from __future__ import annotations

import math

import pytest
from sql_copilot.nlp.bm25 import Bm25Index
from sql_copilot.nlp.normalise import detect_language, normalise, tokenize
from sql_copilot.nlp.retrieval import Retriever


def norm(parts, text):
    return normalise(text, parts.layer.language, parts.vocabulary.words)


def test_tokens_fold_case_accents_and_punctuation():
    assert tokenize("Penjualan  BERSIH, café; rata-rata?") == ["penjualan", "bersih", "cafe", "rata-rata"]
    assert tokenize("Januari s/d Maret") == ["januari", "sampai", "maret"]


def test_abbreviations_and_suffixes_are_normalised(parts):
    assert norm(parts, "brp penjualannya cab bdg bln lalu").tokens == (
        "berapa",
        "penjualan",
        "cabang",
        "bdg",
        "bulan",
        "lalu",
    )
    assert norm(parts, "rata2 nilai pesanan").tokens[0] == "rata-rata"


def test_an_unknown_word_keeps_its_suffix(parts):
    assert norm(parts, "lainnya").tokens == ("lainnya",)


@pytest.mark.parametrize(
    ("question", "language"),
    [
        ("Berapa penjualan bersih per cabang bulan lalu?", "id"),
        ("What were net sales by branch last month?", "en"),
        ("Gross sales last month", "en"),
        ("Penjualan kategori minuman bulan lalu", "id"),
    ],
)
def test_language_follows_the_question(parts, question, language):
    assert detect_language(tokenize(question), parts.layer.language) == language


def test_bm25_matches_a_hand_computed_score():
    index = Bm25Index([["net", "revenue"], ["gross", "sales"], ["net", "returns", "rate"]], k1=1.5, b=0.75)
    idf_net = math.log(1 + (3 - 2 + 0.5) / (2 + 0.5))
    average = 7 / 3
    expected = idf_net * 1 * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 2 / average))
    assert index.score(["net"], 0) == pytest.approx(expected)
    assert index.scores(["unknown"]) == [0.0, 0.0, 0.0]


def test_rare_terms_outrank_common_ones():
    index = Bm25Index([["penjualan", "bersih"], ["penjualan", "kotor"], ["retur"]])
    scores = index.scores(["penjualan", "bersih"])
    assert scores[0] > scores[1] > scores[2]


def test_retrieval_ranks_the_named_measure_first(parts):
    ranked = Retriever(parts.layer).rank(norm(parts, "penjualan bersih per cabang").tokens)
    assert ranked[0].name == "net_revenue"
    assert any(item.kind == "dimension" and item.name == "branch" for item in ranked)


def test_the_slice_is_closed_over_join_paths(parts):
    slice_ = Retriever(parts.layer).retrieve(norm(parts, "penjualan kotor per segmen pelanggan").tokens, "analyst")
    assert "gross_sales" in slice_.measures
    assert {"order_lines", "orders", "customers"} <= set(slice_.entities)
    assert "returns" not in slice_.entities


def test_hidden_measures_never_enter_a_scoped_slice(parts):
    tokens = norm(parts, "laba kotor per kategori").tokens
    assert "gross_profit" in Retriever(parts.layer).retrieve(tokens, "analyst").measures
    assert "gross_profit" not in Retriever(parts.layer).retrieve(tokens, "branch_manager").measures


def test_a_question_about_nothing_retrieves_nothing(parts):
    assert Retriever(parts.layer).retrieve(norm(parts, "cuaca hari minggu").tokens, "analyst").measures == ()
