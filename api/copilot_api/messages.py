"""API copy and codes. Engine errors keep the engine's codes and copy (``sql_copilot.messages``)."""

from __future__ import annotations

from typing import Final

from sql_copilot import messages as engine

BAD_REQUEST: Final = "bad_request"
NOT_FOUND: Final = "not_found"
VALIDATION_ERROR: Final = "validation_error"
PERSONA_NOT_FOUND: Final = "persona_not_found"
INTERNAL_ERROR: Final = engine.INTERNAL_ERROR
SERVICE_UNAVAILABLE: Final = "service_unavailable"
REPORT_NOT_FOUND: Final = "report_not_found"

API_MESSAGES: Final[dict[str, str]] = {
    BAD_REQUEST: "The request could not be understood.",
    NOT_FOUND: "Nothing exists at this address.",
    VALIDATION_ERROR: "Some fields are missing or invalid.",
    PERSONA_NOT_FOUND: "That persona does not exist. Choose one from the list.",
    SERVICE_UNAVAILABLE: "The copilot is starting or unavailable. Try again shortly.",
    REPORT_NOT_FOUND: "No evaluation report has been published yet. Run npm run eval:publish.",
}


def error_message(code: str) -> str:
    return API_MESSAGES.get(code) or engine.error_message(code)
