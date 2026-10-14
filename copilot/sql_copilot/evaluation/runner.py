"""Run every evaluation case through the real pipeline and compare with the gold rows.

Gold SQL runs on the same hardened connection as everything else, unguarded because it is trusted test data.
Candidates run exactly as a user's question would: planner (or model, when one is configured), guardrails
with the case's persona, cost guard, executor.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from ..errors import CopilotError, QuestionNotUnderstoodError, SqlRefusedError
from ..personas import DEFAULT_PERSONA, PersonaDirectory
from ..pipeline import Copilot
from ..version import app_version
from .compare import results_match
from .dataset import EvalCase, GuardrailCase
from .report import (
    CORRECT,
    ERROR,
    INCORRECT,
    NOT_COVERED,
    REFUSED_EXPECTED,
    REFUSED_UNEXPECTED,
    CaseResult,
    EvalReport,
    GuardrailResult,
    summarise,
)

ALLOWED = "allowed"


def run_case(copilot: Copilot, personas: PersonaDirectory, case: EvalCase) -> CaseResult:
    persona = case.persona or DEFAULT_PERSONA
    base = {
        "id": case.id,
        "category": case.category,
        "question": case.question,
        "persona": persona,
        "note": case.note,
        "expects_refusal": case.expect_error is not None,
    }
    started = time.perf_counter()
    try:
        answer = copilot.ask(case.question, personas.principal(persona))
    except QuestionNotUnderstoodError as error:
        reason = error.details.get("reason", "") if isinstance(error.details, dict) else ""
        return CaseResult(**base, outcome=NOT_COVERED, provenance="handover", detail=reason)
    except CopilotError as error:
        details = error.details if isinstance(error.details, dict) else {}
        expected = case.expect_error is not None and error.code == case.expect_error
        return CaseResult(
            **base,
            outcome=REFUSED_EXPECTED if expected else REFUSED_UNEXPECTED,
            provenance=str(details.get("provenance", "planner")),
            detail=error.code,
            candidate_sql=str(details.get("sql", "")),
        )
    elapsed = round((time.perf_counter() - started) * 1000, 1)
    if case.expect_error is not None or case.gold is None:
        return CaseResult(
            **base,
            outcome=INCORRECT,
            provenance=answer.provenance,
            candidate_sql=answer.sql,
            candidate_rows=answer.row_count,
            detail="expected refusal",
            elapsed_ms=elapsed,
        )
    try:
        gold = copilot.parts.warehouse.query(case.gold)
    except Exception as error:
        return CaseResult(
            **base, outcome=ERROR, provenance=answer.provenance, detail=f"gold failed: {type(error).__name__}"
        )
    matched = results_match(gold, answer.rows, ordered=case.ordered)
    return CaseResult(
        **base,
        outcome=CORRECT if matched else INCORRECT,
        provenance=answer.provenance,
        candidate_sql=answer.sql,
        gold_rows=len(gold),
        candidate_rows=answer.row_count,
        elapsed_ms=elapsed,
    )


def run_guardrail_case(copilot: Copilot, personas: PersonaDirectory, case: GuardrailCase) -> GuardrailResult:
    persona = case.persona or DEFAULT_PERSONA
    actual = ALLOWED
    try:
        copilot.check_sql(case.sql, personas.principal(persona))
    except SqlRefusedError as error:
        rules = (
            [item["rule"] for item in error.details.get("violations", [])] if isinstance(error.details, dict) else []
        )
        actual = case.expect if case.expect in rules else (rules[0] if rules else error.code)
    except CopilotError as error:
        actual = error.code
    return GuardrailResult(
        id=case.id, sql=case.sql, persona=persona, expect=case.expect, actual=actual, passed=actual == case.expect
    )


def run_evaluation(
    copilot: Copilot, personas: PersonaDirectory, cases: list[EvalCase], guardrail_cases: list[GuardrailCase], mode: str
) -> EvalReport:
    results = [run_case(copilot, personas, case) for case in cases]
    guardrails = [run_guardrail_case(copilot, personas, case) for case in guardrail_cases]
    summary, categories = summarise(results, guardrails)
    info = copilot.parts.warehouse.info
    return EvalReport(
        generated_at=datetime.now(UTC).isoformat(timespec="seconds"),
        version=app_version(),
        mode=mode,
        as_of=copilot.parts.as_of.isoformat(),
        warehouse={key: info.get(key, "") for key in ("seed", "start", "end")},
        summary=summary,
        categories=categories,
        cases=results,
        guardrails=guardrails,
    )
