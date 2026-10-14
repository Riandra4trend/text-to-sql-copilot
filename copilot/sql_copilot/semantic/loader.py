"""Read the semantic layer YAML files and check every cross reference before anything uses them."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import sqlglot
import yaml
from pydantic import ValidationError
from sqlglot import exp

from ..errors import SemanticModelError
from ..version import REPOSITORY_ROOT
from .layer import DIALECT, SemanticLayer

DEFAULT_FOLDER = REPOSITORY_ROOT / "semantic"
FILES = ("entities", "metrics", "time", "access", "language")


def _read(folder: Path, name: str) -> dict[str, Any]:
    path = folder / f"{name}.yaml"
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise SemanticModelError(details=[f"{path.name}: {error}"]) from error
    if not isinstance(loaded, dict):
        raise SemanticModelError(details=[f"{path.name}: expected a mapping"])
    return loaded


def _column_exists(layer: SemanticLayer, qualified: str) -> bool:
    table, _, column = qualified.partition(".")
    return layer.has_entity(table) and layer.entity(table).column(column) is not None


def _reachable(layer: SemanticLayer, start: str, qualified: str) -> bool:
    table = qualified.partition(".")[0]
    return layer.join_path(start, table) is not None


def _expression_problems(layer: SemanticLayer, entity: str, expression: str, owner: str) -> list[str]:
    problems = []
    for column in sqlglot.parse_one(expression, read=DIALECT).find_all(exp.Column):
        qualified = f"{column.table or entity}.{column.name}"
        if not _column_exists(layer, qualified) or not _reachable(layer, entity, qualified):
            problems.append(f"measure {owner}: unknown or unreachable column {qualified}")
    return problems


def _measure_problems(layer: SemanticLayer) -> list[str]:
    names = {measure.name for measure in layer.measures}
    problems = [
        f"ranking word {word}: unknown measure {name}"
        for word, name in layer.language.ranking.implied_measures.items()
        if name not in names
    ]
    for measure in layer.measures:
        if measure.kind == "derived":
            inputs = layer.formula_inputs(measure)
            bad = [name for name in inputs if name not in names or layer.measure(name).kind != "base"]
            problems += [f"measure {measure.name}: formula input {name} is not a base measure" for name in bad]
            continue
        if not (measure.entity and measure.aggregation and measure.expression and measure.time):
            problems.append(f"measure {measure.name}: a base measure needs entity, aggregation, expression and time")
            continue
        if not layer.has_entity(measure.entity):
            problems.append(f"measure {measure.name}: unknown entity {measure.entity}")
            continue
        problems += _expression_problems(layer, measure.entity, measure.expression, measure.name)
        for qualified in (measure.time, *(item.column for item in measure.filters)):
            if not _column_exists(layer, qualified) or not _reachable(layer, measure.entity, qualified):
                problems.append(f"measure {measure.name}: unknown or unreachable column {qualified}")
    return problems


def _reference_problems(layer: SemanticLayer) -> list[str]:
    problems = []
    for entity in layer.entities:
        key = entity.column(entity.primary_key)
        if key is None:
            problems.append(f"entity {entity.name}: primary key {entity.primary_key} is not a column")
        elif key.visible_to is not None:
            problems.append(f"entity {entity.name}: primary key {entity.primary_key} must be visible to every role")
    for edge in layer.joins:
        target = layer.entity(edge.target) if layer.has_entity(edge.target) else None
        if target is None or target.primary_key != edge.target_column:
            problems.append(f"{edge.source}.{edge.source_column}: must reference a primary key")
    for dimension in layer.dimensions:
        if not _column_exists(layer, dimension.column):
            problems.append(f"dimension {dimension.name}: unknown column {dimension.column}")
    roles = {role.name for role in layer.access.roles}
    restricted = [c.visible_to for e in layer.entities for c in e.columns if c.visible_to]
    restricted += [m.visible_to for m in layer.measures if m.visible_to]
    problems += [f"unknown role {role}" for group in restricted for role in group if role not in roles]
    for policy in layer.access.row_policies:
        if policy.via is not None:
            columns = [f"{policy.table}.{policy.via.column}", f"{policy.via.table}.{policy.via.key}"]
        else:
            columns = [f"{policy.table}.{policy.column}"]
        problems += [f"row policy {policy.table}: unknown column {c}" for c in columns if not _column_exists(layer, c)]
    return problems


def _unique_problems(layer: SemanticLayer) -> list[str]:
    groups = {
        "entity": [e.name for e in layer.entities],
        "alias": [e.alias for e in layer.entities],
        "measure": [m.name for m in layer.measures],
        "dimension": [d.name for d in layer.dimensions],
    }
    return [
        f"duplicate {kind} {name}" for kind, names in groups.items() for name in set(names) if names.count(name) > 1
    ]


def validate(layer: SemanticLayer) -> None:
    problems = _unique_problems(layer) + _reference_problems(layer) + _measure_problems(layer)
    if problems:
        raise SemanticModelError(details=problems)


def load_semantic_layer(folder: Path = DEFAULT_FOLDER) -> SemanticLayer:
    raw = {name: _read(folder, name) for name in FILES}
    document = {
        "entities": raw["entities"].get("entities"),
        "measures": raw["metrics"].get("measures"),
        "dimensions": raw["metrics"].get("dimensions"),
        "time": raw["time"],
        "access": raw["access"],
        "language": raw["language"],
    }
    try:
        layer = SemanticLayer.model_validate(document)
    except ValidationError as error:
        details = [f"{'.'.join(str(p) for p in item['loc'])}: {item['msg']}" for item in error.errors()]
        raise SemanticModelError(details=details) from error
    validate(layer)
    return layer
