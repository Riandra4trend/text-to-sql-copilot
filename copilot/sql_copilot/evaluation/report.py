"""The evaluation report and how its headline numbers are counted.

* answerable: cases with gold SQL (expected refusals are counted separately)
* coverage: answerable cases the planner compiled, without a model
* accuracy on covered: compiled cases whose rows match the gold rows
* accuracy overall: matching cases over all answerable ones, so a question the planner declined counts as missed
* scope gate: every row-scope case must pass; it is reported apart from the score, not averaged into it
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

TOutcome = Literal["correct", "incorrect", "not_covered", "refused_expected", "refused_unexpected", "error"]
CORRECT: TOutcome = "correct"
INCORRECT: TOutcome = "incorrect"
NOT_COVERED: TOutcome = "not_covered"
REFUSED_EXPECTED: TOutcome = "refused_expected"
REFUSED_UNEXPECTED: TOutcome = "refused_unexpected"
ERROR: TOutcome = "error"
SCOPE = "scope"


class CaseResult(BaseModel):
    id: str
    category: str
    question: str
    persona: str
    expects_refusal: bool = False
    outcome: TOutcome
    provenance: str
    candidate_sql: str = ""
    gold_rows: int = 0
    candidate_rows: int = 0
    detail: str = ""
    note: str = ""
    elapsed_ms: float = 0.0


class GuardrailResult(BaseModel):
    id: str
    sql: str
    persona: str
    expect: str
    actual: str
    passed: bool


class CategorySummary(BaseModel):
    category: str
    cases: int
    covered: int
    correct: int


class EvalSummary(BaseModel):
    cases: int
    answerable: int
    covered: int
    correct: int
    incorrect: int
    not_covered: int
    errors: int
    coverage: float
    accuracy_covered: float
    accuracy_overall: float
    scope_gate_passed: bool
    refusals_expected: int
    refusals_passed: int
    guardrail_cases: int
    guardrail_passed: int


class EvalReport(BaseModel):
    generated_at: str
    version: str
    mode: str
    as_of: str
    warehouse: dict[str, str]
    summary: EvalSummary
    categories: list[CategorySummary]
    cases: list[CaseResult]
    guardrails: list[GuardrailResult]


def _ratio(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0


def summarise(cases: list[CaseResult], guardrails: list[GuardrailResult]) -> tuple[EvalSummary, list[CategorySummary]]:
    refusals = [case for case in cases if case.expects_refusal]
    answerable = [case for case in cases if not case.expects_refusal]
    covered = [case for case in answerable if case.outcome in (CORRECT, INCORRECT)]
    correct = [case for case in covered if case.outcome == CORRECT]
    scope_cases = [case for case in cases if case.category == SCOPE]
    summary = EvalSummary(
        cases=len(cases),
        answerable=len(answerable),
        covered=len(covered),
        correct=len(correct),
        incorrect=len(covered) - len(correct),
        not_covered=sum(1 for case in answerable if case.outcome == NOT_COVERED),
        errors=sum(1 for case in answerable if case.outcome in (ERROR, REFUSED_UNEXPECTED)),
        coverage=_ratio(len(covered), len(answerable)),
        accuracy_covered=_ratio(len(correct), len(covered)),
        accuracy_overall=_ratio(len(correct), len(answerable)),
        scope_gate_passed=all(case.outcome in (CORRECT, REFUSED_EXPECTED) for case in scope_cases),
        refusals_expected=len(refusals),
        refusals_passed=sum(1 for case in refusals if case.outcome == REFUSED_EXPECTED),
        guardrail_cases=len(guardrails),
        guardrail_passed=sum(1 for result in guardrails if result.passed),
    )
    categories = []
    for category in dict.fromkeys(case.category for case in answerable):
        members = [case for case in answerable if case.category == category]
        categories.append(
            CategorySummary(
                category=category,
                cases=len(members),
                covered=sum(1 for case in members if case.outcome in (CORRECT, INCORRECT)),
                correct=sum(1 for case in members if case.outcome == CORRECT),
            )
        )
    return summary, categories
