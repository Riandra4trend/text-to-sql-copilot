"""Helpers for API tests."""

from __future__ import annotations

from copilot_api.main import create_app
from copilot_api.services import build_services
from copilot_api.settings import ApiSettings
from sql_copilot.pipeline import Copilot
from starlette.testclient import TestClient


def client_for(settings: ApiSettings, copilot: Copilot) -> TestClient:
    return TestClient(create_app(settings, build_services(settings, copilot)))
