"""Shared route dependencies."""

from __future__ import annotations

from fastapi import Request

from ..errors import ServiceUnavailableError
from ..services import Services

PERSONA_HEADER = "X-Persona"


def get_services(request: Request) -> Services:
    services = getattr(request.app.state, "services", None)
    if services is None:
        raise ServiceUnavailableError()
    assert isinstance(services, Services)
    return services
