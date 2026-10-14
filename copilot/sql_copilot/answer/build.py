"""Typed answer columns and lineage, from the compiled plan when there is one and from the result otherwise."""

from __future__ import annotations

from collections.abc import Sequence

from ..execution.executor import QueryResult
from ..guardrails.model import GuardedQuery
from ..planner.compiler import DIMENSION_ROLE, GRAIN_ROLE, OutputColumn
from ..planner.plan import Plan
from ..semantic.layer import SemanticLayer
from ..semantic.model import MeasureSpec, TLanguage
from .model import AnswerColumn, Lineage, LineageMeasure


def _label(layer: SemanticLayer, output: OutputColumn, language: TLanguage) -> str:
    if output.role == DIMENSION_ROLE:
        return layer.dimension(output.name).label.text(language)
    if output.role == GRAIN_ROLE:
        return next(grain.label.text(language) for grain in layer.time.grains if grain.name == output.name)
    return layer.measure(output.name).label.text(language)


def governing_measure(layer: SemanticLayer, column: str) -> MeasureSpec | None:
    """The longest measure name inside a column name: net_revenue_this_month is formatted as net revenue."""
    found = [measure for measure in layer.measures if measure.name in column]
    return max(found, key=lambda measure: len(measure.name)) if found else None


def answer_columns(
    result: QueryResult, layer: SemanticLayer, language: TLanguage, outputs: Sequence[OutputColumn] | None
) -> tuple[AnswerColumn, ...]:
    planned = {output.name: output for output in outputs or ()}
    measures = {measure.name: measure for measure in layer.measures}
    columns = []
    for column in result.columns:
        output = planned.get(column.name)
        if output is not None:
            columns.append(
                AnswerColumn(
                    name=column.name,
                    label=_label(layer, output, language),
                    kind=column.kind,
                    format=output.format,
                    role=output.role,
                )
            )
            continue
        exact = measures.get(column.name)
        measure = exact or (governing_measure(layer, column.name) if column.kind == "number" else None)
        label = exact.label.text(language) if exact else column.name.replace("_", " ").capitalize()
        columns.append(
            AnswerColumn(name=column.name, label=label, kind=column.kind, format=measure.format if measure else None)
        )
    return tuple(columns)


def lineage(plan: Plan | None, guarded: GuardedQuery, layer: SemanticLayer, language: TLanguage) -> Lineage:
    if plan is None:
        return Lineage(tables=guarded.tables, columns=guarded.columns)
    measures = []
    for name in plan.measures:
        measure = layer.measure(name)
        formula = measure.formula or f"{(measure.aggregation or '').upper()}({measure.entity}.{measure.expression})"
        if measure.filters:
            formula += " WHERE " + " AND ".join(f"{item.column} = '{item.equals}'" for item in measure.filters)
        measures.append(
            LineageMeasure(
                name=name,
                label=measure.label.text(language),
                definition=measure.definition.text(language),
                formula=formula,
                owner=measure.owner.team,
                contact=measure.owner.contact,
            )
        )
    return Lineage(
        measures=tuple(measures),
        dimensions=tuple(layer.dimension(name).label.text(language) for name in plan.dimensions),
        tables=guarded.tables,
        columns=guarded.columns,
        period=plan.period,
        filters=plan.filters,
    )
