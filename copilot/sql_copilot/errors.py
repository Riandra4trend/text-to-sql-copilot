"""Typed failures with stable codes. The API maps each class to a status once, at the HTTP boundary.

``retryable`` marks the failures a language model may correct: a syntax error, a reference to something that
does not exist, or a database error. A guardrail refusal is final, so a model cannot probe the rules by retrying.
``details`` is safe to show a client; ``feedback`` is the text a model receives on a retry and never more.
"""

from __future__ import annotations

from typing import Any, ClassVar

from . import messages


class CopilotError(Exception):
    code: ClassVar[str] = messages.INTERNAL_ERROR
    retryable: ClassVar[bool] = False

    def __init__(self, details: Any = None, feedback: str | None = None) -> None:
        super().__init__(self.code)
        self.details = details
        self.feedback = feedback


class SemanticModelError(CopilotError):
    code = messages.SEMANTIC_MODEL_INVALID


class WarehouseUnavailableError(CopilotError):
    code = messages.WAREHOUSE_UNAVAILABLE


class QuestionNotUnderstoodError(CopilotError):
    code = messages.QUESTION_NOT_UNDERSTOOD


class ModelUnavailableError(CopilotError):
    code = messages.MODEL_UNAVAILABLE


class MeasureNotAllowedError(CopilotError):
    code = messages.MEASURE_NOT_ALLOWED


class SqlRefusedError(CopilotError):
    code = messages.SQL_REFUSED


class SqlSyntaxError(CopilotError):
    code = messages.SQL_SYNTAX_ERROR
    retryable = True


class UnknownReferenceError(CopilotError):
    code = messages.UNKNOWN_REFERENCE
    retryable = True


class QueryTooExpensiveError(CopilotError):
    code = messages.QUERY_TOO_EXPENSIVE


class QueryTimeoutError(CopilotError):
    code = messages.QUERY_TIMEOUT


class QueryFailedError(CopilotError):
    code = messages.QUERY_FAILED
    retryable = True


class AttemptsExhaustedError(CopilotError):
    code = messages.ATTEMPTS_EXHAUSTED
