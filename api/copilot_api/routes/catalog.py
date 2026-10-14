"""Read-only views: personas, examples, the semantic model and its ERD, the guardrail policy, the evaluation."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request
from sql_copilot.semantic.erd import Erd, build_erd

from ..errors import ReportNotFoundError
from ..schemas import Example, PersonaOut
from ..views import guardrail_view, persona_view, semantic_view
from .deps import get_services

router = APIRouter(prefix="/api")


@router.get("/personas")
def personas(request: Request) -> list[PersonaOut]:
    services = get_services(request)
    layer = services.copilot.parts.layer
    return [persona_view(persona, layer) for persona in services.personas.all()]


@router.get("/examples")
def examples(request: Request) -> list[Example]:
    return get_services(request).examples


@router.get("/semantic")
def semantic(request: Request) -> dict[str, Any]:
    return semantic_view(get_services(request).copilot.parts)


@router.get("/semantic/erd")
def erd(request: Request) -> Erd:
    return build_erd(get_services(request).copilot.parts.layer)


@router.get("/guardrails")
def guardrails(request: Request) -> dict[str, Any]:
    return guardrail_view(get_services(request).copilot.parts.layer)


@router.get("/evaluation")
def evaluation(request: Request) -> dict[str, Any]:
    path = get_services(request).settings.report_path
    if not path.is_file():
        raise ReportNotFoundError()
    report: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return report
