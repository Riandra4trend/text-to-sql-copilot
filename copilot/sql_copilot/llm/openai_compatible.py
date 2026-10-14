"""An adapter for any OpenAI-compatible chat completions endpoint, using only the standard library.

It is used only when LLM_PROVIDER=openai_compatible and a key is configured; tests replace the transport, so
no test ever opens a connection. A provider's error text goes to the log under the request id, never to a
client.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from ..errors import ModelUnavailableError
from .adapter import LlmPrompt

OPENAI_COMPATIBLE = "openai_compatible"
TIMEOUT_S = 30.0
log = logging.getLogger("copilot.llm")

Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]


def http_transport(url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        body: dict[str, Any] = json.loads(response.read().decode("utf-8"))
        return body


def build_payload(model: str, prompt: LlmPrompt) -> dict[str, Any]:
    return {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "system", "content": prompt.system}, {"role": "user", "content": prompt.user}],
    }


def read_reply(body: dict[str, Any]) -> str:
    choices = body.get("choices") or []
    message = choices[0].get("message", {}) if choices else {}
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ModelUnavailableError(details={"provider": OPENAI_COMPATIBLE})
    return content


class OpenAiCompatibleLlm:
    def __init__(self, base_url: str, model: str, api_key: str, transport: Transport = http_transport) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._api_key = api_key
        self._transport = transport

    @property
    def name(self) -> str:
        return OPENAI_COMPATIBLE

    @property
    def label(self) -> str:
        return f"{self._model} (OpenAI-compatible API)"

    def can_answer(self, question_key: str) -> bool:
        return bool(question_key)

    def complete(self, prompt: LlmPrompt) -> str:
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self._api_key}"}
        try:
            body = self._transport(self._url, headers, build_payload(self._model, prompt))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as error:
            log.warning(
                "model request failed", extra={"provider": OPENAI_COMPATIBLE, "error_type": type(error).__name__}
            )
            raise ModelUnavailableError(details={"provider": OPENAI_COMPATIBLE}) from error
        return read_reply(body)
