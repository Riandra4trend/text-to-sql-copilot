"""API settings: the engine's settings plus where the web build, the published report and the demo files live."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field
from sql_copilot.personas import DEFAULT_PERSONAS
from sql_copilot.settings import ENV_FILE, EngineSettings
from sql_copilot.version import REPOSITORY_ROOT

ENV_FIELDS = {"WEB_DIST": "web_dist", "EVAL_REPORT": "report_path", "HISTORY_SIZE": "history_size"}


class ApiSettings(BaseModel):
    service: str = "copilot-api"
    engine: EngineSettings = Field(default_factory=EngineSettings)
    web_dist: Path = REPOSITORY_ROOT / "web" / "dist"
    report_path: Path = REPOSITORY_ROOT / "docs" / "results" / "eval-planner.json"
    examples_path: Path = REPOSITORY_ROOT / "demo" / "examples.yaml"
    personas_path: Path = DEFAULT_PERSONAS
    history_size: int = Field(default=20, ge=1, le=200)

    @classmethod
    def from_env(cls, env_file: Path = ENV_FILE) -> ApiSettings:
        engine = EngineSettings.from_env(env_file)
        values: dict[str, object] = {"engine": engine}
        values.update({field: os.environ[name] for name, field in ENV_FIELDS.items() if os.environ.get(name)})
        return cls.model_validate(values)
