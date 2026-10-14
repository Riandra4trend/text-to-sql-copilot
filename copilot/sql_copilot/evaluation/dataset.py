"""Evaluation cases: questions with gold SQL, and statements the guardrails must refuse."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from ..version import REPOSITORY_ROOT

DEFAULT_QUESTIONS = REPOSITORY_ROOT / "eval" / "questions.yaml"
DEFAULT_GUARDRAILS = REPOSITORY_ROOT / "eval" / "guardrails.yaml"


class EvalCase(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    category: str
    question: str
    gold: str | None = None
    ordered: bool = False
    persona: str | None = None
    expect_error: str | None = None
    note: str = ""


class GuardrailCase(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    sql: str
    expect: str
    persona: str | None = None


def load_cases(path: Path = DEFAULT_QUESTIONS) -> list[EvalCase]:
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [EvalCase.model_validate(item) for item in document.get("cases", [])]


def load_guardrail_cases(path: Path = DEFAULT_GUARDRAILS) -> list[GuardrailCase]:
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [GuardrailCase.model_validate(item) for item in document.get("cases", [])]
