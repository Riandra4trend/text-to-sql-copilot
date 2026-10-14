"""Shared test fixtures: one freshly seeded warehouse per test session, built in a temporary folder."""

from __future__ import annotations

from pathlib import Path

import pytest
from retail_warehouse.config import SeedConfig
from retail_warehouse.seed import build_warehouse
from sql_copilot.access import Principal
from sql_copilot.engine import build_parts
from sql_copilot.parts import CopilotParts
from sql_copilot.personas import PersonaDirectory, load_personas
from sql_copilot.pipeline import Copilot
from sql_copilot.semantic.layer import SemanticLayer
from sql_copilot.settings import EngineSettings


@pytest.fixture(scope="session")
def warehouse_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("warehouse") / "warehouse.duckdb"
    build_warehouse(path, SeedConfig())
    return path


@pytest.fixture(scope="session")
def engine_settings(warehouse_path: Path) -> EngineSettings:
    return EngineSettings(warehouse_path=warehouse_path, llm_provider="none")


@pytest.fixture(scope="session")
def parts(engine_settings: EngineSettings) -> CopilotParts:
    return build_parts(engine_settings, llm=None, use_settings_llm=False)


@pytest.fixture(scope="session")
def copilot(parts: CopilotParts) -> Copilot:
    return Copilot(parts)


@pytest.fixture(scope="session")
def layer(parts: CopilotParts) -> SemanticLayer:
    return parts.layer


@pytest.fixture(scope="session")
def personas(parts: CopilotParts) -> PersonaDirectory:
    return load_personas(parts.warehouse, parts.layer)


@pytest.fixture
def analyst() -> Principal:
    return Principal(user_id="test-analyst", role="analyst")


@pytest.fixture
def bandung(personas: PersonaDirectory) -> Principal:
    return personas.principal("manajer-bandung")
