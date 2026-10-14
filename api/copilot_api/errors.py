"""The one place an exception becomes a response: ``{"error": {"code", "message", "details", "request_id"}}``.

Engine errors keep their stable codes; their ``details`` are built by the engine to be client-safe (guardrail
rules, the SQL that was refused, attempt codes). Database and provider error text never reaches a client: it
travels in the error's ``feedback``, which only a model sees on a retry, and in the log.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sql_copilot import messages as engine
from sql_copilot.errors import CopilotError
from sql_copilot.logs import REQUEST_ID
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import messages

log = logging.getLogger("copilot.api.errors")

ENGINE_STATUS: dict[str, int] = {
    engine.QUESTION_NOT_UNDERSTOOD: 422,
    engine.MEASURE_NOT_ALLOWED: 403,
    engine.SQL_REFUSED: 403,
    engine.SQL_SYNTAX_ERROR: 422,
    engine.UNKNOWN_REFERENCE: 422,
    engine.QUERY_TOO_EXPENSIVE: 422,
    engine.QUERY_FAILED: 422,
    engine.ATTEMPTS_EXHAUSTED: 422,
    engine.QUERY_TIMEOUT: 504,
    engine.MODEL_UNAVAILABLE: 503,
    engine.WAREHOUSE_UNAVAILABLE: 503,
}


class AppError(Exception):
    status_code = 400
    code = messages.BAD_REQUEST

    def __init__(self, details: Any = None) -> None:
        super().__init__(self.code)
        self.details = details


class PersonaNotFoundError(AppError):
    status_code = 404
    code = messages.PERSONA_NOT_FOUND


class ReportNotFoundError(AppError):
    status_code = 404
    code = messages.REPORT_NOT_FOUND


class ServiceUnavailableError(AppError):
    status_code = 503
    code = messages.SERVICE_UNAVAILABLE


def envelope(status: int, code: str, details: Any = None) -> JSONResponse:
    body = {
        "error": {
            "code": code,
            "message": messages.error_message(code),
            "details": details,
            "request_id": REQUEST_ID.get(),
        }
    }
    return JSONResponse(status_code=status, content=body)


async def _app_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    return envelope(error.status_code, error.code, error.details)


async def _engine_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, CopilotError)
    status = ENGINE_STATUS.get(error.code, 500)
    log.info("request refused", extra={"code": error.code, "status": status})
    if status >= 500 and error.code not in ENGINE_STATUS:
        return envelope(500, messages.INTERNAL_ERROR)
    return envelope(status, error.code, error.details)


async def _validation_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    details = [
        {"loc": [str(part) for part in item.get("loc", ())], "msg": item.get("msg", "")} for item in error.errors()
    ]
    return envelope(422, messages.VALIDATION_ERROR, details)


async def _http_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, StarletteHTTPException)
    code = messages.NOT_FOUND if error.status_code == 404 else messages.BAD_REQUEST
    return envelope(error.status_code, code)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(CopilotError, _engine_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
