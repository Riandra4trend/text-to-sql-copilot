"""Guardrail results: violations refuse a statement, notices explain what was changed before it ran."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

from .. import messages


class Violation(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule: str
    subject: str = ""

    @property
    def message(self) -> str:
        return messages.RULE_MESSAGES.get(self.rule, messages.RULE_MESSAGES[messages.RULE_NOT_A_QUERY])

    def public(self) -> dict[str, str]:
        return {"rule": self.rule, "message": self.message, "subject": self.subject}


class Notice(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str


def notice(code: str, **values: Any) -> Notice:
    return Notice(code=code, message=messages.NOTICE_MESSAGES[code].format(**values))


class GuardedQuery(BaseModel):
    """A statement that passed every check, rewritten for the principal and capped, ready for the cost guard."""

    model_config = ConfigDict(frozen=True)

    original_sql: str
    sql: str
    notices: tuple[Notice, ...]
    tables: tuple[str, ...]
    columns: tuple[str, ...]
    scoped_tables: tuple[str, ...]
    injected: tuple[str, ...]


class CostEstimate(BaseModel):
    model_config = ConfigDict(frozen=True)

    peak_rows: int
    budget: int
