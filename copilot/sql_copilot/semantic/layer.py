"""The loaded semantic layer and the lookups every stage uses."""

from __future__ import annotations

from collections import deque
from functools import cached_property

import sqlglot
from sqlglot import exp

from .model import (
    AccessSpec,
    DimensionSpec,
    EntitySpec,
    Frozen,
    JoinEdge,
    LanguageSpec,
    MeasureSpec,
    RoleSpec,
    RowPolicySpec,
    TimeSpec,
)

DIALECT = "duckdb"


class SemanticLayer(Frozen):
    entities: tuple[EntitySpec, ...]
    measures: tuple[MeasureSpec, ...]
    dimensions: tuple[DimensionSpec, ...]
    time: TimeSpec
    access: AccessSpec
    language: LanguageSpec

    @cached_property
    def _entities(self) -> dict[str, EntitySpec]:
        return {entity.name: entity for entity in self.entities}

    @cached_property
    def _measures(self) -> dict[str, MeasureSpec]:
        return {measure.name: measure for measure in self.measures}

    @cached_property
    def _dimensions(self) -> dict[str, DimensionSpec]:
        return {dimension.name: dimension for dimension in self.dimensions}

    def entity(self, name: str) -> EntitySpec:
        return self._entities[name]

    def has_entity(self, name: str) -> bool:
        return name in self._entities

    def measure(self, name: str) -> MeasureSpec:
        return self._measures[name]

    def dimension(self, name: str) -> DimensionSpec:
        return self._dimensions[name]

    def role(self, name: str) -> RoleSpec:
        return next(role for role in self.access.roles if role.name == name)

    def row_policy(self, table: str) -> RowPolicySpec | None:
        return next((policy for policy in self.access.row_policies if policy.table == table), None)

    @cached_property
    def joins(self) -> tuple[JoinEdge, ...]:
        edges = []
        for entity in self.entities:
            for column in entity.columns:
                if column.references:
                    target, target_column = column.references.split(".", 1)
                    edges.append(
                        JoinEdge(
                            source=entity.name, source_column=column.name, target=target, target_column=target_column
                        )
                    )
        return tuple(edges)

    def join_path(self, start: str, target: str) -> tuple[JoinEdge, ...] | None:
        """Shortest chain of many-to-one joins from ``start`` to ``target``; ties go to declaration order.

        Following many-to-one edges only means a join can never multiply the rows of the starting fact,
        which is what keeps a SUM over that fact correct whatever dimensions are added.
        """
        queue: deque[tuple[str, tuple[JoinEdge, ...]]] = deque([(start, ())])
        seen = {start}
        while queue:
            current, path = queue.popleft()
            if current == target:
                return path
            for edge in self.joins:
                if edge.source == current and edge.target not in seen:
                    seen.add(edge.target)
                    queue.append((edge.target, (*path, edge)))
        return None

    def formula_inputs(self, measure: MeasureSpec) -> tuple[str, ...]:
        if measure.formula is None:
            return ()
        tree = sqlglot.parse_one(measure.formula, read=DIALECT)
        return tuple(dict.fromkeys(column.name for column in tree.find_all(exp.Column)))

    def base_measures(self, name: str) -> tuple[MeasureSpec, ...]:
        measure = self.measure(name)
        if measure.kind == "base":
            return (measure,)
        return tuple(self.measure(inner) for inner in self.formula_inputs(measure))

    def measure_entities(self, name: str) -> tuple[str, ...]:
        """Every entity a measure touches: its fact, and the tables of its date, filters and expression."""
        entities: list[str] = []
        for base in self.base_measures(name):
            if base.entity is None:
                continue
            references = [base.time or "", *(item.column for item in base.filters)]
            if base.expression:
                tree = sqlglot.parse_one(base.expression, read=DIALECT)
                references += [f"{column.table}.{column.name}" for column in tree.find_all(exp.Column) if column.table]
            entities += [base.entity, *(reference.split(".", 1)[0] for reference in references if reference)]
        return tuple(dict.fromkeys(entities))

    def measure_visible(self, measure: MeasureSpec, role: str) -> bool:
        bases = self.base_measures(measure.name)
        return all(item.visible_to is None or role in item.visible_to for item in (measure, *bases))

    def visible_columns(self, role: str) -> dict[str, tuple[str, ...]]:
        return {
            entity.name: tuple(
                column.name for column in entity.columns if column.visible_to is None or role in column.visible_to
            )
            for entity in self.entities
        }

    def column_types(self, role: str) -> dict[str, dict[str, str]]:
        visible = self.visible_columns(role)
        return {
            entity.name: {column.name: column.type for column in entity.columns if column.name in visible[entity.name]}
            for entity in self.entities
        }
