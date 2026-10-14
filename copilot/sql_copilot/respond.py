"""Assemble an answer from an executed statement, or the details of a handover nobody could answer."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from . import messages
from .access import Principal
from .answer.build import answer_columns, lineage
from .answer.chart import suggest_chart
from .answer.model import MODEL, Answer, AttemptRecord, TProvenance
from .answer.narrative import explain_plan, explain_sql, headline
from .execution.executor import QueryResult
from .guardrails.model import CostEstimate, GuardedQuery, Notice
from .nlp.normalise import NormalisedQuestion
from .nlp.retrieval import RetrievedItem, SchemaSlice
from .parts import CopilotParts
from .planner.compiler import CompiledQuery
from .planner.plan import ASC, Handover, MatchedTerm, Plan
from .trace import Clock

SUGGESTIONS = 3


@dataclass(frozen=True)
class Executed:
    guarded: GuardedQuery
    cost: CostEstimate
    cost_notice: Notice
    result: QueryResult


class Respond:
    def __init__(self, parts: CopilotParts) -> None:
        self._parts = parts

    def _scope(self, principal: Principal, language: str) -> str:
        return principal.scope_label if principal.is_scoped else messages.SCOPE_ALL[language]

    def build(
        self,
        question: NormalisedQuestion,
        principal: Principal,
        executed: Executed,
        clock: Clock,
        *,
        provenance: TProvenance,
        plan: Plan | None = None,
        compiled: CompiledQuery | None = None,
        retrieval: Sequence[RetrievedItem] = (),
        attempts: Sequence[AttemptRecord] = (),
        terms: Sequence[MatchedTerm] = (),
    ) -> Answer:
        parts = self._parts
        layer = parts.layer
        language = question.language
        result = executed.result
        columns = answer_columns(result, layer, language, compiled.outputs if compiled else None)
        chart = suggest_chart(columns, result.rows)
        ascending = plan is not None and plan.direction == ASC
        scope = self._scope(principal, language)
        data_range = (parts.warehouse.first_day, parts.warehouse.last_day)
        if plan is not None:
            explanation = explain_plan(plan, layer, scope, data_range)
        else:
            source = parts.llm.label if provenance == MODEL and parts.llm else None
            explanation = explain_sql(language, source, executed.guarded.tables, scope)
        clock.mark("answer", chart.kind)
        label = parts.llm.label if provenance == MODEL and parts.llm else provenance
        return Answer(
            question=question.original,
            normalised=question.text,
            language=language,
            provenance=provenance,
            provenance_label=label,
            sql=executed.guarded.sql,
            original_sql=executed.guarded.original_sql,
            injected=executed.guarded.injected,
            columns=columns,
            rows=result.rows,
            row_count=len(result.rows),
            truncated=result.truncated,
            chart=chart,
            headline=headline(
                columns, result.rows, chart, ascending, language, plan.grain if plan else None, parts.warehouse.last_day
            ),
            explanation=explanation,
            lineage=lineage(plan, executed.guarded, layer, language),
            scope=scope,
            notices=(*executed.guarded.notices, executed.cost_notice),
            cost=executed.cost,
            retrieval=tuple(retrieval),
            terms=plan.terms if plan else tuple(terms),
            attempts=tuple(attempts),
            trace=tuple(clock.steps),
            cached=result.cached,
            as_of=parts.as_of,
            data_through=parts.warehouse.last_day,
            elapsed_ms=clock.elapsed_ms,
        )

    def handover_details(self, handover: Handover, slice_: SchemaSlice) -> dict[str, Any]:
        template = messages.HANDOVER_MESSAGES.get(
            handover.reason, messages.HANDOVER_MESSAGES[messages.HANDOVER_UNKNOWN_WORDS]
        )
        words = list(handover.words)
        if handover.reason == messages.HANDOVER_DIMENSION_NOT_APPLICABLE and len(words) == 2:
            reason_text = template.format(dimension=words[0], measure=words[1])
        else:
            reason_text = template.format(words=", ".join(words))
        layer = self._parts.layer
        suggestions = [layer.measure(name).label.en for name in slice_.measures[:SUGGESTIONS]]
        return {
            "reason": handover.reason,
            "reason_text": reason_text,
            "words": words,
            "suggestions": suggestions,
            "terms": [term.model_dump() for term in handover.terms],
        }
