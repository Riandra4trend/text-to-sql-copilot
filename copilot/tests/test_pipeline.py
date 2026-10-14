"""The whole pipeline: planner answers, model answers with self-correction, and refusals that stay final."""

from __future__ import annotations

import pytest
from copilot_support import scripted
from sql_copilot.errors import (
    AttemptsExhaustedError,
    MeasureNotAllowedError,
    QuestionNotUnderstoodError,
    SqlRefusedError,
)

HANDOVER = "Kategori apa yang paling banyak diretur kecuali Minuman bulan lalu?"
JOIN = "FROM returns r JOIN products p ON r.product_id = p.product_id"
WRONG = f"```sql\nSELECT p.category_name, SUM(r.refund_amount) {JOIN} GROUP BY 1\n```"
RIGHT = (
    f"```sql\nSELECT p.category, SUM(r.refund_amount) AS returns_amount {JOIN} "
    "WHERE p.category <> 'Minuman' GROUP BY 1\n```"
)


def test_a_planner_answer_carries_sql_lineage_notices_and_trace(copilot, analyst):
    answer = copilot.ask("Berapa penjualan bersih per cabang bulan lalu?", analyst)
    assert answer.provenance == "planner"
    assert answer.row_count == 12
    assert answer.chart.kind == "bar"
    assert answer.headline.startswith("Cabang Jakarta Barat memimpin dengan Rp ")
    assert answer.lineage.measures[0].owner == "Finance"
    assert answer.lineage.tables == ("branches", "order_lines", "orders", "returns")
    assert [n.code for n in answer.notices] == ["limit_added", "cost_checked"]
    assert [step.stage for step in answer.trace] == [
        "normalise",
        "plan",
        "retrieve",
        "compile",
        "guard",
        "cost",
        "execute",
        "answer",
    ]
    assert "1 September 2026 sampai 30 September 2026" in answer.explanation[0]


def test_the_same_question_scoped_to_a_branch_manager(copilot, bandung):
    answer = copilot.ask("Berapa penjualan bersih per cabang bulan lalu?", bandung)
    assert [row[0] for row in answer.rows] == ["Cabang Bandung"]
    assert answer.scope == "Cabang Bandung"
    assert "branch_id IN (3)" in answer.injected
    assert answer.explanation[-1] == "Cakupan: Cabang Bandung."


def test_an_english_question_gets_an_english_explanation(copilot, analyst):
    answer = copilot.ask("What was the average order value by customer segment in 2025?", analyst)
    assert answer.language == "en"
    assert answer.headline.startswith("Grosir leads with Rp ")
    assert answer.explanation[0].startswith("Average order value by customer segment for 2025")


def test_a_hidden_measure_is_refused_before_any_sql(copilot, bandung):
    with pytest.raises(MeasureNotAllowedError) as raised:
        copilot.ask("Laba kotor per kategori kuartal lalu", bandung)
    assert raised.value.details == {"measures": ["Gross profit"]}


def test_without_a_model_a_handover_explains_itself(copilot, analyst):
    with pytest.raises(QuestionNotUnderstoodError) as raised:
        copilot.ask(HANDOVER, analyst)
    details = raised.value.details
    assert details["reason"] == "negation"
    assert details["reason_text"] == "The planner does not compile exclusions such as kecuali."


def test_the_model_corrects_an_unknown_column_once(parts, analyst):
    copilot, llm = scripted(parts, {HANDOVER: [WRONG, RIGHT]})
    answer = copilot.ask(HANDOVER, analyst)
    assert answer.provenance == "model"
    assert [a.error_code for a in answer.attempts] == ["unknown_reference", None]
    assert "category_name" in llm.prompts[1].user
    assert "Minuman" not in [row[0] for row in answer.rows]
    assert answer.provenance_label == "Scripted demo model"


def test_a_refusal_is_final_and_is_not_retried(parts, analyst):
    copilot, llm = scripted(parts, {HANDOVER: ["```sql\nSELECT credit_limit FROM customers\n```", RIGHT]})
    with pytest.raises(SqlRefusedError) as raised:
        copilot.ask(HANDOVER, analyst)
    assert len(llm.prompts) == 1
    assert raised.value.details["provenance"] == "model"
    assert raised.value.details["attempts"] == [
        {"sql": "SELECT credit_limit FROM customers", "error_code": "sql_refused"}
    ]
    assert raised.value.details["handover"]["reason"] == "negation"
    assert raised.value.details["model"] == "Scripted demo model"
    assert "customers" not in raised.value.details["slice"]["tables"]


def test_three_failures_exhaust_the_attempts(parts, analyst):
    copilot, llm = scripted(parts, {HANDOVER: [WRONG, WRONG, WRONG, RIGHT]})
    with pytest.raises(AttemptsExhaustedError) as raised:
        copilot.ask(HANDOVER, analyst)
    assert len(llm.prompts) == 3
    assert len(raised.value.details["attempts"]) == 3


def test_model_sql_is_scoped_like_any_other(parts, bandung):
    copilot, _ = scripted(parts, {HANDOVER: [RIGHT]})
    answer = copilot.ask(HANDOVER, bandung)
    assert "branch_id IN (3)" in answer.sql
    assert answer.scope == "Cabang Bandung"


def test_an_empty_result_is_an_answer(copilot, analyst):
    answer = copilot.ask("Penjualan kotor hari ini", analyst)
    assert answer.row_count == 1
    assert answer.rows[0][0] is None


def test_user_sql_runs_through_the_same_guardrails(copilot, bandung):
    answer = copilot.run_sql("SELECT channel, COUNT(*) AS order_count FROM orders GROUP BY channel", bandung, "id")
    assert answer.provenance == "user"
    assert "branch_id IN (3)" in answer.sql
    assert answer.explanation[0].startswith("Ini SQL Anda sendiri")
    with pytest.raises(SqlRefusedError) as raised:
        copilot.run_sql("DROP TABLE orders", bandung)
    assert raised.value.details["provenance"] == "user"


def test_check_sql_reports_without_running(copilot, bandung):
    check = copilot.check_sql("SELECT order_number FROM orders", bandung)
    assert check.guarded.scoped_tables == ("orders",)
    assert [n.code for n in check.notices] == ["row_scope_applied", "limit_added", "cost_checked"]


def test_a_trend_headline_skips_the_unfinished_month(copilot, analyst):
    answer = copilot.ask("Tren penjualan bersih per bulan tahun ini", analyst)
    assert answer.chart.kind == "line"
    assert answer.headline.startswith("Bulan penuh terakhir (Sep 2026)")
