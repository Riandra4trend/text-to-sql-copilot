"""Group base measures by the fact they aggregate, and collect the joins each fact needs.

Two base measures share a group, and so one aggregate query, only when they read the same fact with the same
date column and the same governed filters; anything else is aggregated separately and joined afterwards.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlglot
from pydantic import BaseModel, ConfigDict
from sqlglot import exp

from ..semantic.layer import DIALECT, SemanticLayer
from ..semantic.model import JoinEdge, MeasureFilter, MeasureSpec


class FactGroup(BaseModel):
    model_config = ConfigDict(frozen=True)

    entity: str
    time: str
    filters: tuple[MeasureFilter, ...]
    measures: tuple[MeasureSpec, ...]


def group_measures(layer: SemanticLayer, requested: Sequence[str]) -> list[FactGroup]:
    groups: dict[tuple[str, str, tuple[MeasureFilter, ...]], list[MeasureSpec]] = {}
    for name in requested:
        for base in layer.base_measures(name):
            key = (base.entity or "", base.time or "", base.filters)
            members = groups.setdefault(key, [])
            if base not in members:
                members.append(base)
    return [
        FactGroup(entity=entity, time=time, filters=filters, measures=tuple(measures))
        for (entity, time, filters), measures in groups.items()
    ]


def _referenced_tables(group: FactGroup) -> list[str]:
    tables = [group.time.split(".", 1)[0], *(item.column.split(".", 1)[0] for item in group.filters)]
    for measure in group.measures:
        tree = sqlglot.parse_one(measure.expression or "", read=DIALECT)
        tables += [column.table for column in tree.find_all(exp.Column) if column.table]
    return tables


def join_edges(layer: SemanticLayer, group: FactGroup, targets: Sequence[str]) -> list[JoinEdge]:
    """The union of the many-to-one paths from the fact to every table the query touches, in path order."""
    edges: list[JoinEdge] = []
    for table in [*_referenced_tables(group), *targets]:
        for edge in layer.join_path(group.entity, table) or ():
            if edge not in edges:
                edges.append(edge)
    return edges
