"""The language model port. The pipeline never imports a provider; it receives an adapter.

Tests and the demo use deterministic adapters, so nothing in CI depends on a network, a key or a model's mood.
"""

from __future__ import annotations

import re
from typing import Protocol

from pydantic import BaseModel, ConfigDict

SQL_BLOCK = re.compile(r"```(?:sql|duckdb)?\s*\n?(.*?)```", re.IGNORECASE | re.DOTALL)


class LlmPrompt(BaseModel):
    model_config = ConfigDict(frozen=True)

    system: str
    user: str
    question_key: str
    attempt: int


class LlmAdapter(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def label(self) -> str: ...

    def can_answer(self, question_key: str) -> bool: ...

    def complete(self, prompt: LlmPrompt) -> str: ...


def extract_sql(response: str) -> str:
    """The first fenced SQL block, else the whole reply; a model's prose around the SQL is dropped."""
    found = SQL_BLOCK.search(response)
    return (found.group(1) if found else response).strip()
