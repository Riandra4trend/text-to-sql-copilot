"""Compile a plan into SQL from the semantic layer, as a syntax tree rather than by string concatenation.

Measures from different facts meet only after aggregation (drill-across): each fact is summed at the
requested grain on its own date column, and the totals are joined with a FULL OUTER JOIN, with a missing side
counted as zero. Joining sales lines to return lines before summing would count a sale once per matching
return, and an inner join would drop a branch that has no returns. Member values and dates enter the tree as
literals, so a value typed by a user can never become SQL.
"""

from __future__ import annotations

from collections.abc import Callable

import sqlglot
from pydantic import BaseModel, ConfigDict
from sqlglot import exp

from ..semantic.layer import DIALECT, SemanticLayer
from ..semantic.model import MeasureSpec
from .expressions import derive, first_present
from .grouping import FactGroup, group_measures, join_edges
from .plan import ASC, Plan

TRUNCATED_GRAINS = frozenset({"week", "month", "quarter", "year"})
DIMENSION_ROLE = "dimension"
GRAIN_ROLE = "grain"
MEASURE_ROLE = "measure"


class OutputColumn(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    role: str
    format: str | None = None


class CompiledQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    sql: str
    outputs: tuple[OutputColumn, ...]


def _date(value: str) -> exp.Expression:
    return exp.cast(exp.Literal.string(value), exp.DataType.Type.DATE)


class Compiler:
    def __init__(self, layer: SemanticLayer) -> None:
        self._layer = layer

    def _column(self, qualified: str) -> exp.Column:
        table, _, column = qualified.partition(".")
        return exp.column(column, table=self._layer.entity(table).alias)

    def _aggregate(self, measure: MeasureSpec, fact_alias: str) -> exp.Expression:
        tree = sqlglot.parse_one(measure.expression or "", read=DIALECT)
        tree = tree.transform(
            lambda node: (
                exp.column(node.name, table=self._layer.entity(node.table).alias if node.table else fact_alias)
                if isinstance(node, exp.Column)
                else node
            )
        )
        aggregations: dict[str, Callable[[exp.Expression], exp.Expression]] = {
            "sum": lambda e: exp.Sum(this=e),
            "count": lambda e: exp.Count(this=e),
            "count_distinct": lambda e: exp.Count(this=exp.Distinct(expressions=[e])),
            "avg": lambda e: exp.Avg(this=e),
            "min": lambda e: exp.Min(this=e),
            "max": lambda e: exp.Max(this=e),
        }
        return aggregations[measure.aggregation or "sum"](tree)

    def _grain(self, plan: Plan, time_column: str) -> exp.Expression:
        column = self._column(time_column)
        if plan.grain not in TRUNCATED_GRAINS:
            return column
        trunc = exp.func("DATE_TRUNC", exp.Literal.string(plan.grain or ""), column)
        return exp.cast(trunc, exp.DataType.Type.DATE)

    def _keys(self, plan: Plan, group: FactGroup) -> list[tuple[str, exp.Expression]]:
        keys: list[tuple[str, exp.Expression]] = [
            (name, self._column(self._layer.dimension(name).column)) for name in plan.dimensions
        ]
        if plan.grain:
            keys.append((plan.grain, self._grain(plan, group.time)))
        return keys

    def group_select(self, plan: Plan, group: FactGroup, outputs: list[tuple[str, exp.Expression]]) -> exp.Select:
        layer = self._layer
        fact = layer.entity(group.entity)
        keys = self._keys(plan, group)
        projections = [expression.as_(name) for name, expression in [*keys, *outputs]]
        select = exp.select(*projections).from_(exp.alias_(exp.to_table(fact.name), fact.alias, table=True))
        targets = [layer.dimension(name).entity for name in (*plan.dimensions, *(f.dimension for f in plan.filters))]
        for edge in join_edges(layer, group, targets):
            target = layer.entity(edge.target)
            condition = exp.EQ(
                this=exp.column(edge.source_column, table=layer.entity(edge.source).alias),
                expression=exp.column(edge.target_column, table=target.alias),
            )
            select = select.join(exp.alias_(exp.to_table(target.name), target.alias, table=True), on=condition)
        conditions: list[exp.Expression] = [
            exp.EQ(this=self._column(item.column), expression=exp.Literal.string(item.equals)) for item in group.filters
        ]
        if plan.period is not None:
            conditions.append(
                exp.Between(
                    this=self._column(group.time),
                    low=_date(plan.period.start.isoformat()),
                    high=_date(plan.period.end.isoformat()),
                )
            )
        for item in plan.filters:
            column = self._column(layer.dimension(item.dimension).column)
            literals = [exp.Literal.string(value) for value in item.values]
            conditions.append(
                exp.EQ(this=column, expression=literals[0]) if len(literals) == 1 else column.isin(*literals)
            )
        if conditions:
            select = select.where(*conditions)
        return select.group_by(*(expression for _, expression in keys)) if keys else select

    def compile(self, plan: Plan) -> CompiledQuery:
        layer = self._layer
        groups = group_measures(layer, plan.measures)
        key_names = [*plan.dimensions, *([plan.grain] if plan.grain else [])]
        if len(groups) == 1:
            group = groups[0]
            fact_alias = layer.entity(group.entity).alias
            aggregates = {m.name: self._aggregate(m, fact_alias) for m in group.measures}
            outputs = [(name, derive(layer, name, lambda base: aggregates[base].copy())) for name in plan.measures]
            query = self.group_select(plan, group, outputs)
        else:
            query = self._drill_across(plan, groups, key_names)
        query = self._order(plan, query, key_names)
        columns = [OutputColumn(name=name, role=DIMENSION_ROLE) for name in plan.dimensions]
        columns += [OutputColumn(name=plan.grain, role=GRAIN_ROLE)] if plan.grain else []
        columns += [
            OutputColumn(name=name, role=MEASURE_ROLE, format=layer.measure(name).format) for name in plan.measures
        ]
        return CompiledQuery(sql=query.sql(dialect=DIALECT, pretty=True), outputs=tuple(columns))

    def _drill_across(self, plan: Plan, groups: list[FactGroup], key_names: list[str]) -> exp.Select:
        names = [f"{group.entity}_totals" for group in groups]
        home = {measure.name: name for group, name in zip(groups, names, strict=True) for measure in group.measures}
        projections = [first_present([exp.column(key, table=n) for n in names]).as_(key) for key in key_names]

        def resolve(base: str) -> exp.Expression:
            return exp.Coalesce(this=exp.column(base, table=home[base]), expressions=[exp.Literal.number(0)])

        projections += [derive(self._layer, name, resolve).as_(name) for name in plan.measures]
        query = exp.select(*projections).from_(names[0])
        for index, name in enumerate(names[1:], start=1):
            if not key_names:
                query = query.join(name, join_type="cross")
                continue
            condition = exp.and_(
                *(
                    exp.EQ(
                        this=first_present([exp.column(k, table=n) for n in names[:index]]),
                        expression=exp.column(k, table=name),
                    )
                    for k in key_names
                )
            )
            query = query.join(name, on=condition, join_type="full outer")
        for group, name in zip(groups, names, strict=True):
            fact_alias = self._layer.entity(group.entity).alias
            outputs = [(m.name, self._aggregate(m, fact_alias)) for m in group.measures]
            query = query.with_(name, as_=self.group_select(plan, group, outputs))
        return query

    def _order(self, plan: Plan, query: exp.Select, key_names: list[str]) -> exp.Select:
        first = plan.measures[0]
        if plan.ranked:
            ordered = [exp.Ordered(this=exp.column(first), desc=plan.direction != ASC, nulls_first=False)]
            ordered += [exp.Ordered(this=exp.column(key)) for key in key_names]
            return query.order_by(*ordered).limit(plan.top_n or 1)
        if plan.grain:
            return query.order_by(*(exp.Ordered(this=exp.column(key)) for key in [plan.grain, *plan.dimensions]))
        if plan.dimensions:
            ordered = [exp.Ordered(this=exp.column(first), desc=True, nulls_first=False)]
            return query.order_by(*ordered, *(exp.Ordered(this=exp.column(key)) for key in plan.dimensions))
        return query
