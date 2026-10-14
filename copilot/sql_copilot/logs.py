"""Structured logging: one JSON object per line, carrying the service, version and request id.

Values travel in ``extra=`` fields, never in the message text. Redaction masks whole values under
sensitive keys and scrubs e-mail addresses, phone numbers and bearer tokens from every string, so a
mistake does not leak a secret or personal data. Redaction is a safety net, not a licence: questions
and SQL are logged by length and hash, never verbatim, because a user may type anything into them. That is also
why sqlglot's own warnings, which quote the statement, are silenced below error level.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from .version import app_version

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)

MASK = "***"
ENV_VAR = "APP_ENV"
LEVEL_VAR = "LOG_LEVEL"
PRODUCTION = "production"
QUIET_LOGGER = "sqlglot"
SENSITIVE_KEY = re.compile(
    r"(?:^|[_-])(?:pass(?:word|wd)?|secret|token|api[_-]?key|authori[sz]ation|cookie|credentials?|dsn|e-?mail|phone"
    r"|question_text)(?:$|[_-])",
    re.IGNORECASE,
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+62|\b0)8\d{7,11}\b")
BEARER = re.compile(r"(?i)bearer\s+[a-z0-9._~+/=-]+")
_RECORD_ATTRS = frozenset(logging.LogRecord("", logging.INFO, "", 0, "", None, None).__dict__) | {
    "message",
    "asctime",
    "color_message",
}


def redact_text(text: str) -> str:
    return BEARER.sub(f"Bearer {MASK}", PHONE.sub(MASK, EMAIL.sub(MASK, text)))


def redact_value(value: Any, key: object = None) -> Any:
    if isinstance(key, str) and SENSITIVE_KEY.search(key):
        return MASK
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {k: redact_value(v, k) for k, v in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [redact_value(item) for item in value]
    return redact_text(str(value))


def fingerprint(text: str) -> str:
    """A short, stable digest that lets log lines about the same question be grouped without storing it."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def record_extras(record: logging.LogRecord) -> dict[str, Any]:
    return {k: v for k, v in record.__dict__.items() if k not in _RECORD_ATTRS and not k.startswith("_")}


class JsonLineFormatter(logging.Formatter):
    def __init__(self, service: str, env: str) -> None:
        super().__init__()
        self._service = service
        self._env = env

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "service": self._service,
            "version": app_version(),
            "env": self._env,
            "logger": record.name,
            "msg": redact_text(record.getMessage()),
        }
        request_id = REQUEST_ID.get()
        if request_id:
            payload["request_id"] = request_id
        for key, value in record_extras(record).items():
            payload.setdefault(key, redact_value(value, key))
        if record.exc_info:
            payload["exc"] = redact_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(service: str, level: str | None = None) -> None:
    env = os.environ.get(ENV_VAR, "development")
    chosen = (level or os.environ.get(LEVEL_VAR) or ("INFO" if env == PRODUCTION else "DEBUG")).upper()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLineFormatter(service, env))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(chosen)
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    access = logging.getLogger("uvicorn.access")
    access.handlers = []
    access.propagate = False
    logging.getLogger(QUIET_LOGGER).setLevel(logging.ERROR)
