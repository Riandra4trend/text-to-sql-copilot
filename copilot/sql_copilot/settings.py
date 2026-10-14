"""Engine settings, read once from the environment, with safe defaults for a local run.

A ``.env`` file at the repository root fills in variables the environment does not set; a real environment
variable always wins. The model provider defaults to the scripted demo model, so nothing needs a key.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .version import REPOSITORY_ROOT

ENV_FILE = REPOSITORY_ROOT / ".env"
COMMENT = "#"
TProvider = Literal["none", "scripted", "openai_compatible"]
ENV_FIELDS = {
    "WAREHOUSE_PATH": "warehouse_path",
    "SEMANTIC_DIR": "semantic_dir",
    "LLM_PROVIDER": "llm_provider",
    "LLM_SCRIPT": "llm_script",
    "LLM_BASE_URL": "llm_base_url",
    "LLM_MODEL": "llm_model",
    "LLM_API_KEY": "llm_api_key",
    "COPILOT_AS_OF": "as_of",
    "CACHE_SIZE": "cache_size",
}


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith(COMMENT) or "=" not in text:
            continue
        key, _, value = text.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


class EngineSettings(BaseModel):
    warehouse_path: Path = REPOSITORY_ROOT / "data" / "warehouse.duckdb"
    semantic_dir: Path = REPOSITORY_ROOT / "semantic"
    llm_provider: TProvider = "scripted"
    llm_script: Path = REPOSITORY_ROOT / "demo" / "llm-script.yaml"
    llm_base_url: str = ""
    llm_model: str = ""
    llm_api_key: str = Field(default="", repr=False)
    as_of: date | None = None
    cache_size: int = Field(default=128, ge=0, le=10_000)

    @classmethod
    def from_env(cls, env_file: Path = ENV_FILE) -> EngineSettings:
        load_env_file(env_file)
        values = {field: os.environ[name] for name, field in ENV_FIELDS.items() if os.environ.get(name)}
        return cls.model_validate(values)
