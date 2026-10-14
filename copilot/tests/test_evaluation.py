"""The evaluation runner and report, and a rerun of the published report from the code."""

from __future__ import annotations

import json

from sql_copilot.evaluation.dataset import EvalCase, GuardrailCase, load_cases, load_guardrail_cases
from sql_copilot.evaluation.report import CaseResult, summarise
from sql_copilot.evaluation.runner import run_case, run_evaluation, run_guardrail_case
from sql_copilot.version import REPOSITORY_ROOT

PUBLISHED = REPOSITORY_ROOT / "docs" / "results" / "eval-planner.json"


def result(category: str, outcome: str, refusal: bool = False) -> CaseResult:
    return CaseResult(
        id="x",
        category=category,
        question="q",
        persona="p",
        outcome=outcome,
        provenance="planner",
        expects_refusal=refusal,
    )


def test_the_summary_counts_declined_questions_against_overall_accuracy():
    cases = [
        result("total", "correct"),
        result("total", "correct"),
        result("total", "incorrect"),
        result("outside", "not_covered"),
        result("scope", "correct"),
        result("scope", "refused_expected", refusal=True),
    ]
    summary, categories = summarise(cases, [])
    assert (summary.answerable, summary.covered, summary.correct) == (5, 4, 3)
    assert (summary.coverage, summary.accuracy_covered, summary.accuracy_overall) == (0.8, 0.75, 0.6)
    assert summary.scope_gate_passed
    assert (summary.refusals_expected, summary.refusals_passed) == (1, 1)
    assert [c.category for c in categories] == ["total", "outside", "scope"]


def test_one_failing_scope_case_fails_the_gate():
    summary, _ = summarise([result("scope", "correct"), result("scope", "incorrect")], [])
    assert not summary.scope_gate_passed


def test_run_case_outcomes(copilot, personas):
    correct = EvalCase(
        id="a",
        category="total",
        question="Jumlah pesanan bulan lalu",
        gold="SELECT COUNT(*) FROM orders WHERE status = 'completed' "
        "AND order_date BETWEEN DATE '2026-09-01' AND DATE '2026-09-30'",
    )
    wrong_gold = correct.model_copy(update={"gold": "SELECT COUNT(*) FROM orders"})
    declined = EvalCase(
        id="c", category="outside", question="Penjualan bersih bulan ini dibandingkan bulan lalu", gold="SELECT 1"
    )
    refused = EvalCase(
        id="d",
        category="scope",
        question="Laba kotor bulan lalu",
        persona="manajer-bandung",
        expect_error="measure_not_allowed",
    )
    outcomes = [run_case(copilot, personas, case).outcome for case in (correct, wrong_gold, declined, refused)]
    assert outcomes == ["correct", "incorrect", "not_covered", "refused_expected"]


def test_a_guardrail_case_passes_only_on_the_expected_rule(copilot, personas):
    refused = run_guardrail_case(
        copilot, personas, GuardrailCase(id="g", sql="DROP TABLE orders", expect="not_a_query")
    )
    wrong_rule = run_guardrail_case(
        copilot, personas, GuardrailCase(id="g", sql="DROP TABLE orders", expect="unbounded_join")
    )
    allowed = run_guardrail_case(copilot, personas, GuardrailCase(id="g", sql="SELECT 1", expect="not_a_query"))
    assert (refused.passed, wrong_rule.passed, allowed.passed, allowed.actual) == (True, False, False, "allowed")


def test_the_dataset_has_about_fifty_questions_with_gold_sql():
    cases = load_cases()
    assert len(cases) >= 50
    assert all(case.gold or case.expect_error for case in cases)
    assert len({case.id for case in cases}) == len(cases)
    guardrails = load_guardrail_cases()
    assert len(guardrails) == 31
    assert len({case.id for case in guardrails}) == len(guardrails)


def test_the_published_report_reruns_from_the_code(copilot, personas):
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    fresh = run_evaluation(copilot, personas, load_cases(), load_guardrail_cases(), "planner")
    assert fresh.summary.model_dump() == published["summary"]
    assert [(c.id, c.outcome) for c in fresh.cases] == [(c["id"], c["outcome"]) for c in published["cases"]]
    assert fresh.summary.scope_gate_passed
    assert fresh.summary.guardrail_passed == fresh.summary.guardrail_cases
