"""The entity relationship diagram of the semantic model, as data the web app lays out and draws.

Generated from the same YAML the planner and the guardrails use, so the picture cannot drift from the rules:
a column hidden from a role is marked, a table under row-level security says by which column.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .layer import SemanticLayer

MANY_TO_ONE = "many_to_one"


class ErdColumn(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    type: str
    description: str
    primary_key: bool
    references: str | None
    visible_to: tuple[str, ...] | None


class ErdEntity(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    kind: str
    label_en: str
    label_id: str
    description: str
    row_policy: str | None
    columns: tuple[ErdColumn, ...]
    measures: tuple[str, ...]


class ErdRelation(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: str
    source_column: str
    target: str
    target_column: str
    cardinality: str


class Erd(BaseModel):
    model_config = ConfigDict(frozen=True)

    entities: tuple[ErdEntity, ...]
    relations: tuple[ErdRelation, ...]


def _policy_text(layer: SemanticLayer, table: str) -> str | None:
    policy = layer.row_policy(table)
    if policy is None:
        return None
    if policy.via is not None:
        return f"{policy.via.column} via {policy.via.table}"
    return policy.column


def build_erd(layer: SemanticLayer) -> Erd:
    entities = []
    for entity in layer.entities:
        measures = tuple(m.name for m in layer.measures if m.kind == "base" and m.entity == entity.name)
        columns = tuple(
            ErdColumn(
                name=c.name,
                type=c.type,
                description=c.description,
                primary_key=c.name == entity.primary_key,
                references=c.references,
                visible_to=c.visible_to,
            )
            for c in entity.columns
        )
        entities.append(
            ErdEntity(
                name=entity.name,
                kind=entity.kind,
                label_en=entity.label.en,
                label_id=entity.label.id,
                description=entity.description,
                row_policy=_policy_text(layer, entity.name),
                columns=columns,
                measures=measures,
            )
        )
    relations = tuple(
        ErdRelation(
            source=e.source,
            source_column=e.source_column,
            target=e.target,
            target_column=e.target_column,
            cardinality=MANY_TO_ONE,
        )
        for e in layer.joins
    )
    return Erd(entities=tuple(entities), relations=relations)
