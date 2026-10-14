"""The copilot: question in, governed answer out, with the same guardrails for every author of SQL.

1. Normalise the question and match it against the semantic layer
2. Retrieve the slice of the layer it needs (BM25)
3. Compile it with the rule-based planner, or, when the planner hands over, ask the model with that slice only
4. Guard the SQL (statement, allow-lists, joins, row-level security, LIMIT), price it, run it with a timeout
5. Build the answer: table, chart suggestion, headline, explanation, lineage, notices and the SQL itself

A model gets up to ``max_retries`` corrections, and only for syntax, unknown-reference and database errors. A
refusal is final, so a model cannot probe the rules, and an empty result is an answer, not an error.
"""

from __future__ import annotations

import logging

from . import messages
from .access import Principal
from .answer.model import MODEL, PLANNER, USER, Answer, AttemptRecord
from .errors import AttemptsExhaustedError, CopilotError, MeasureNotAllowedError, QuestionNotUnderstoodError
from .guardrails.cost import estimate
from .llm.adapter import extract_sql
from .llm.prompt import FailedAttempt, build_prompt
from .logs import fingerprint
from .nlp.normalise import NormalisedQuestion, normalise
from .nlp.retrieval import SchemaSlice
from .outcome import SqlCheck, with_context
from .parts import CopilotParts
from .planner.plan import Handover, Plan
from .planner.vocabulary import MEASURE, MEMBER, RANK_MEASURE
from .respond import Executed, Respond
from .semantic.model import EN, TLanguage
from .trace import Clock

log = logging.getLogger("copilot.pipeline")


class Copilot:
    def __init__(self, parts: CopilotParts) -> None:
        self.parts = parts
        self._respond = Respond(parts)

    def normalise(self, question: str) -> NormalisedQuestion:
        return normalise(question, self.parts.layer.language, self.parts.vocabulary.words)

    def _execute(self, sql: str, principal: Principal, clock: Clock) -> Executed:
        parts = self.parts
        guarded = parts.guardrails.check(sql, principal)
        clock.mark("guard", ", ".join(n.code for n in guarded.notices) or "passed")
        cursor = parts.warehouse.cursor()
        try:
            cost, cost_notice = estimate(cursor, guarded.sql, parts.guardrails.limits.max_estimated_rows)
        finally:
            cursor.close()
        clock.mark("cost", f"peak {cost.peak_rows} rows")
        result = parts.executor.run(guarded.sql)
        clock.mark("execute", f"{len(result.rows)} rows{' (cached)' if result.cached else ''}")
        return Executed(guarded=guarded, cost=cost, cost_notice=cost_notice, result=result)

    def ask(self, question: str, principal: Principal) -> Answer:
        clock = Clock()
        normalised = self.normalise(question)
        clock.mark("normalise", normalised.text)
        outcome = self.parts.planner.plan(normalised)
        clock.mark("plan", "compiled" if isinstance(outcome, Plan) else f"handover: {outcome.reason}")
        members = [term.target for term in outcome.terms if term.kind == MEMBER]
        measures = [term.target for term in outcome.terms if term.kind in (MEASURE, RANK_MEASURE)]
        slice_ = self.parts.retriever.retrieve(normalised.tokens, principal.role, members, measures)
        clock.mark("retrieve", ", ".join(item.name for item in slice_.items[:5]))
        if isinstance(outcome, Plan):
            return self._ask_planner(normalised, outcome, slice_, principal, clock)
        return self._ask_model(normalised, outcome, slice_, principal, clock)

    def _ask_planner(
        self, normalised: NormalisedQuestion, plan: Plan, slice_: SchemaSlice, principal: Principal, clock: Clock
    ) -> Answer:
        layer = self.parts.layer
        hidden = [name for name in plan.measures if not layer.measure_visible(layer.measure(name), principal.role)]
        if hidden:
            raise MeasureNotAllowedError(details={"measures": [layer.measure(n).label.en for n in hidden]})
        compiled = self.parts.compiler.compile(plan)
        clock.mark("compile", f"{len(plan.measures)} measures")
        try:
            executed = self._execute(compiled.sql, principal, clock)
        except CopilotError as error:
            raise with_context(error, compiled.sql, PLANNER, []) from error
        answer = self._respond.build(
            normalised,
            principal,
            executed,
            clock,
            plan=plan,
            compiled=compiled,
            provenance=PLANNER,
            retrieval=slice_.items,
        )
        self._log(answer)
        return answer

    def _ask_model(
        self,
        normalised: NormalisedQuestion,
        handover: Handover,
        slice_: SchemaSlice,
        principal: Principal,
        clock: Clock,
    ) -> Answer:
        parts = self.parts
        llm = parts.llm
        if llm is None or slice_.is_empty or not llm.can_answer(normalised.text):
            raise QuestionNotUnderstoodError(details=self._respond.handover_details(handover, slice_))
        failures: list[FailedAttempt] = []
        attempts: list[AttemptRecord] = []
        handover_info = self._respond.handover_details(handover, slice_)
        story = {
            "handover": {key: handover_info[key] for key in ("reason", "reason_text", "words")},
            "model": llm.label,
            "slice": {"tables": list(slice_.entities), "measures": list(slice_.measures)},
        }
        context = (parts.layer, slice_, parts.members)
        dates = (parts.as_of, parts.warehouse.first_day, parts.warehouse.last_day)
        for _ in range(parts.guardrails.limits.max_retries + 1):
            prompt = build_prompt(normalised.original, normalised.text, context, principal, dates, failures)
            sql = extract_sql(llm.complete(prompt))
            clock.mark("generate", f"attempt {len(attempts) + 1} by {llm.name}")
            try:
                executed = self._execute(sql, principal, clock)
            except CopilotError as error:
                attempts.append(AttemptRecord(sql=sql, error_code=error.code))
                if not error.retryable:
                    raise with_context(error, sql, MODEL, attempts, story) from error
                failures.append(FailedAttempt(sql=sql, feedback=error.feedback or messages.error_message(error.code)))
                continue
            attempts.append(AttemptRecord(sql=sql))
            answer = self._respond.build(
                normalised,
                principal,
                executed,
                clock,
                provenance=MODEL,
                retrieval=slice_.items,
                attempts=tuple(attempts),
                terms=handover.terms,
            )
            self._log(answer)
            return answer
        raise AttemptsExhaustedError(
            details={"attempts": [a.model_dump() for a in attempts], "provenance": MODEL, **story}
        )

    def run_sql(self, sql: str, principal: Principal, language: TLanguage = EN) -> Answer:
        clock = Clock()
        try:
            executed = self._execute(sql, principal, clock)
        except CopilotError as error:
            raise with_context(error, sql, USER, []) from error
        question = NormalisedQuestion(original="", tokens=(), language=language)
        return self._respond.build(question, principal, executed, clock, provenance=USER)

    def check_sql(self, sql: str, principal: Principal) -> SqlCheck:
        guarded = self.parts.guardrails.check(sql, principal)
        cursor = self.parts.warehouse.cursor()
        try:
            cost, cost_notice = estimate(cursor, guarded.sql, self.parts.guardrails.limits.max_estimated_rows)
        finally:
            cursor.close()
        return SqlCheck(guarded=guarded, cost=cost, notices=(*guarded.notices, cost_notice))

    @staticmethod
    def _log(answer: Answer) -> None:
        log.info(
            "question answered",
            extra={
                "question_hash": fingerprint(answer.normalised),
                "provenance": answer.provenance,
                "rows": answer.row_count,
                "cached": answer.cached,
                "elapsed_ms": answer.elapsed_ms,
            },
        )
