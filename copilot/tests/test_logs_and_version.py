"""Structured logs carry the version and redact secrets; the version comes from the root package.json."""

from __future__ import annotations

import json
import logging

from sql_copilot.logs import REQUEST_ID, JsonLineFormatter, fingerprint, redact_text
from sql_copilot.version import REPOSITORY_ROOT, app_version, package_version


def line(message: str, **extra: object) -> dict:
    record = logging.LogRecord("copilot.test", logging.INFO, __file__, 1, message, None, None)
    record.__dict__.update(extra)
    return json.loads(JsonLineFormatter("copilot-test", "test").format(record))


def test_a_log_line_is_one_json_object_with_the_standard_fields():
    token = REQUEST_ID.set("req-12345678")
    try:
        payload = line("question answered", rows=12)
    finally:
        REQUEST_ID.reset(token)
    assert payload["service"] == "copilot-test"
    assert payload["version"] == app_version()
    assert payload["request_id"] == "req-12345678"
    assert payload["rows"] == 12
    assert {"ts", "level", "env", "logger", "msg"} <= payload.keys()


def test_secrets_and_personal_data_are_masked():
    payload = line(
        "sent to kepala.bdg@example.invalid by 081234567890",
        llm_api_key="fake-key-for-tests",
        password="x",
        details={"authorization": "Bearer abc.def"},
        guardrail_passed=20,
    )
    assert payload["msg"] == "sent to *** by ***"
    assert payload["llm_api_key"] == "***"
    assert payload["password"] == "***"
    assert payload["details"] == {"authorization": "***"}
    assert payload["guardrail_passed"] == 20


def test_bearer_tokens_are_scrubbed_from_text():
    assert redact_text("header Bearer eyJhbGciOi.payload.sig here") == "header Bearer *** here"


def test_questions_are_logged_by_fingerprint():
    assert fingerprint("penjualan bersih") == fingerprint("penjualan bersih")
    assert len(fingerprint("penjualan bersih")) == 12


def test_the_version_is_the_root_package_json():
    root = json.loads((REPOSITORY_ROOT / "package.json").read_text(encoding="utf-8"))
    assert app_version() == root["version"] == package_version(REPOSITORY_ROOT / "package.json")


def test_a_missing_package_json_has_no_version(tmp_path):
    assert package_version(tmp_path / "package.json") is None
