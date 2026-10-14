"""What a failed or checked statement carries back: the check result, and the context attached to an error."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .answer.model import AttemptRecord, TProvenance
from .errors import CopilotError
from .guardrails.model import CostEstimate, GuardedQuery, Notice


@dataclass(frozen=True)
class SqlCheck:
    guarded: GuardedQuery
    cost: CostEstimate
    notices: tuple[Notice, ...]


def with_context(
    error: CopilotError,
    sql: str,
    provenance: TProvenance,
    attempts: list[AttemptRecord],
    extra: dict[str, Any] | None = None,
) -> CopilotError:
    """Attach what the client may see about the failed statement: its SQL, author, attempts and handover."""
    base = error.details if isinstance(error.details, dict) else {"detail": error.details} if error.details else {}
    error.details = {
        **base,
        "sql": sql,
        "provenance": provenance,
        "attempts": [a.model_dump() for a in attempts],
        **(extra or {}),
    }
    return error
