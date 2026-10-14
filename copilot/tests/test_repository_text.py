"""Repository writing rules: no em or en dash, or a glyph standing in for one, and list items without a full stop."""

from __future__ import annotations

import re
from pathlib import Path

from sql_copilot.version import REPOSITORY_ROOT

SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "data",
    "__pycache__",
    ".ruff_cache",
    ".mypy_cache",
    "test-results",
    ".pytest_cache",
}
TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".ts",
    ".tsx",
    ".css",
    ".json",
    ".toml",
    ".yml",
    ".yaml",
    ".html",
    ".txt",
    ".example",
    ".sql",
    "",
}
SKIP_FILES = {"uv.lock", "package-lock.json"}
FORBIDDEN = (chr(0x2014), chr(0x2013))
LOOKALIKES = tuple(
    chr(code) for code in (0x2012, 0x2015, 0x2212, 0x2500, 0x2501, 0x2E3A, 0x2E3B, 0xFE31, 0xFE32, 0xFE58)
)
BACKSLASH = chr(92)
ESCAPED = tuple(f"{BACKSLASH}u{code}" for code in ("2013", "2014", "{2013}", "{2014}"))
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\S")


def text_files() -> list[Path]:
    found = []
    for path in REPOSITORY_ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(REPOSITORY_ROOT).parts):
            continue
        if path.is_file() and path.suffix in TEXT_SUFFIXES and path.name not in SKIP_FILES:
            found.append(path)
    return found


def test_no_em_or_en_dash_or_lookalike_anywhere():
    offenders = [
        str(path.relative_to(REPOSITORY_ROOT))
        for path in text_files()
        if any(mark in path.read_text(encoding="utf-8", errors="ignore") for mark in FORBIDDEN + LOOKALIKES)
    ]
    assert offenders == []


def test_no_escaped_dash_that_would_render_as_one():
    offenders = [
        str(path.relative_to(REPOSITORY_ROOT))
        for path in text_files()
        if any(mark in path.read_text(encoding="utf-8", errors="ignore").lower() for mark in ESCAPED)
    ]
    assert offenders == []


def test_markdown_list_items_have_no_closing_full_stop():
    offenders = []
    for path in text_files():
        if path.suffix != ".md":
            continue
        in_code = False
        for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if text.strip().startswith("```"):
                in_code = not in_code
            stripped = text.rstrip()
            if not in_code and LIST_ITEM.match(text) and stripped.endswith(".") and not stripped.endswith("..."):
                offenders.append(f"{path.relative_to(REPOSITORY_ROOT)}:{number}")
    assert offenders == []
