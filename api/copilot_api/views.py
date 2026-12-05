"""Read-only views of the semantic layer and the guardrail policy, shaped for the web app."""

from __future__ import annotations

from typing import Any

from sql_copilot.guardrails.allowlist import ALLOWED_FUNCTIONS
from sql_copilot.guardrails.names import CATALOGUE_SCHEMA
from sql_copilot.parts import CopilotParts
from sql_copilot.personas import Persona
from sql_copilot.planner.periods import resolve_relative
from sql_copilot.semantic.layer import SemanticLayer
from sql_copilot.semantic.model import MeasureSpec

from .schemas import PersonaOut

MAX_MEMBERS = 40


def persona_view(persona: Persona, layer: SemanticLayer) -> PersonaOut:
    role = layer.role(persona.role)
    return PersonaOut(
        id=persona.id,
        name_en=persona.name.en,
        name_id=persona.name.id,
        role=persona.role,
        role_en=role.label.en,
        role_id=role.label.id,
        scope=persona.scope,
        description_en=persona.description.en,
        description_id=persona.description.id,
    )


def formula_text(measure: MeasureSpec) -> str:
    if measure.formula:
        return measure.formula
    text = f"{(measure.aggregation or '').upper()}({measure.entity}.{measure.expression})"
    if measure.filters:
        text += " WHERE " + " AND ".join(f"{f.column} = '{f.equals}'" for f in measure.filters)
    return text


def semantic_view(parts: CopilotParts) -> dict[str, Any]:
    layer = parts.layer
    measures = [
        {
            "name": m.name,
            "label_en": m.label.en,
            "label_id": m.label.id,
            "kind": m.kind,
            "definition_en": m.definition.en,
            "definition_id": m.definition.id,
            "formula": formula_text(m),
            "time": m.time,
            "format": m.format,
            "owner": m.owner.team,
            "contact": m.owner.contact,
            "synonyms": list(m.synonyms),
            "visible_to": list(m.visible_to) if m.visible_to else None,
        }
        for m in layer.measures
    ]
    dimensions = [
        {
            "name": d.name,
            "label_en": d.label.en,
            "label_id": d.label.id,
            "column": d.column,
            "synonyms": list(d.synonyms),
            "members": list(parts.members.values.get(d.name, ()))[:MAX_MEMBERS],
        }
        for d in layer.dimensions
    ]
    periods = []
    for period in layer.time.periods:
        resolved = resolve_relative(period.name, parts.as_of, period.label.en, period.label.id)
        periods.append(
            {
                "name": period.name,
                "label_en": period.label.en,
                "label_id": period.label.id,
                "synonyms": list(period.synonyms),
                "start": resolved.start.isoformat(),
                "end": resolved.end.isoformat(),
            }
        )
    grains = [
        {"name": g.name, "label_en": g.label.en, "label_id": g.label.id, "synonyms": list(g.synonyms)}
        for g in layer.time.grains
    ]
    return {
        "as_of": parts.as_of.isoformat(),
        "first_day": parts.warehouse.first_day.isoformat(),
        "data_through": parts.warehouse.last_day.isoformat(),
        "measures": measures,
        "dimensions": dimensions,
        "grains": grains,
        "periods": periods,
    }


def guardrail_view(layer: SemanticLayer) -> dict[str, Any]:
    roles = []
    for role in layer.access.roles:
        visible = layer.visible_columns(role.name)
        hidden = [f"{e.name}.{c.name}" for e in layer.entities for c in e.columns if c.name not in visible[e.name]]
        hidden_measures = [m.label.en for m in layer.measures if not layer.measure_visible(m, role.name)]
        roles.append(
            {
                "name": role.name,
                "label_en": role.label.en,
                "label_id": role.label.id,
                "row_scope": role.row_scope,
                "hidden_columns": hidden,
                "hidden_measures": hidden_measures,
            }
        )
    policies = []
    for policy in layer.access.row_policies:
        rule = (
            f"{policy.via.column} IN (SELECT {policy.via.key} FROM {CATALOGUE_SCHEMA}.{policy.via.table} ...)"
            if policy.via
            else f"{policy.column} IN (your branches)"
        )
        policies.append({"table": policy.table, "rule": rule})
    return {
        "limits": layer.access.guardrails.model_dump(),
        "allowed_tables": [e.name for e in layer.entities],
        "roles": roles,
        "row_policies": policies,
        "allowed_function_count": len(ALLOWED_FUNCTIONS),
    }
