"""Request and response shapes at the HTTP boundary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field
from sql_copilot.guardrails.model import CostEstimate, Notice

MAX_QUESTION = 500
MAX_SQL = 20_000


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=MAX_QUESTION)


class SqlRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=MAX_SQL)
    language: Literal["en", "id"] = "en"


class CheckResponse(BaseModel):
    sql: str
    original_sql: str
    notices: tuple[Notice, ...]
    injected: tuple[str, ...]
    tables: tuple[str, ...]
    columns: tuple[str, ...]
    cost: CostEstimate


class PersonaOut(BaseModel):
    id: str
    name_en: str
    name_id: str
    role: str
    role_en: str
    role_id: str
    scope: str
    description_en: str
    description_id: str


class Example(BaseModel):
    question: str
    kind: Literal["planner", "model", "refusal"]


class HealthOut(BaseModel):
    status: str
    service: str
    version: str
    as_of: str
    data_through: str
    model: str
