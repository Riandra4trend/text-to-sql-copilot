"""API fixtures: the app wired to the session's warehouse, with no model unless a test scripts one."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from api_support import client_for
from copilot_api.settings import ApiSettings
from sql_copilot.pipeline import Copilot
from sql_copilot.settings import EngineSettings
from starlette.testclient import TestClient


@pytest.fixture(scope="session")
def api_settings(engine_settings: EngineSettings, tmp_path_factory: pytest.TempPathFactory) -> ApiSettings:
    return ApiSettings(engine=engine_settings, web_dist=tmp_path_factory.mktemp("no-web-build"))


@pytest.fixture(scope="session")
def client(api_settings: ApiSettings, copilot: Copilot) -> Iterator[TestClient]:
    with client_for(api_settings, copilot) as test_client:
        yield test_client


@pytest.fixture
def web_dist(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>Text-to-SQL Copilot</title>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("export {};", encoding="utf-8")
    return tmp_path
