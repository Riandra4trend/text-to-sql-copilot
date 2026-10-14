"""Health: status, product version, the data's as-of date and the model in use."""

from __future__ import annotations

from fastapi import APIRouter, Request
from sql_copilot.version import app_version

from ..schemas import HealthOut
from .deps import get_services

router = APIRouter()
OK = "ok"
NO_MODEL = "none"


@router.get("/health")
def health(request: Request) -> HealthOut:
    services = get_services(request)
    parts = services.copilot.parts
    return HealthOut(
        status=OK,
        service=services.settings.service,
        version=app_version(),
        as_of=parts.as_of.isoformat(),
        data_through=parts.warehouse.last_day.isoformat(),
        model=parts.llm.label if parts.llm else NO_MODEL,
    )
