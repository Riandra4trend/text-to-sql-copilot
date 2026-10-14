"""``copilot-ask``: ask one question (or run one statement) from the terminal and write the answer as JSON.

The answer goes to stdout as one JSON document; log lines stay at warning level so they do not mix with it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import messages
from .answer.model import Answer
from .engine import build_copilot
from .errors import CopilotError
from .logs import configure_logging
from .personas import DEFAULT_PERSONA, load_personas
from .settings import EngineSettings

SERVICE = "copilot-ask"
QUIET = "WARNING"
SHOWN_ROWS = 20


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=SERVICE, description="Ask the copilot one question")
    parser.add_argument("text", help="the question, or SQL with --sql")
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--persona", default=DEFAULT_PERSONA)
    parser.add_argument("--sql", action="store_true", help="run the text as SQL through the guardrails")
    return parser.parse_args(argv)


def summary(answer: Answer) -> dict[str, Any]:
    return {
        "headline": answer.headline,
        "provenance": answer.provenance_label,
        "scope": answer.scope,
        "columns": [column.label for column in answer.columns],
        "rows": [list(row) for row in answer.rows[:SHOWN_ROWS]],
        "row_count": answer.row_count,
        "explanation": list(answer.explanation),
        "notices": [notice.message for notice in answer.notices],
        "sql": answer.sql,
    }


def write(document: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(document, indent=2, ensure_ascii=False, default=str) + "\n")


def main(argv: list[str] | None = None) -> int:
    configure_logging(SERVICE, QUIET)
    args = parse_args(argv)
    settings = EngineSettings.from_env()
    if args.warehouse is not None:
        settings = settings.model_copy(update={"warehouse_path": args.warehouse})
    copilot = build_copilot(settings)
    principal = load_personas(copilot.parts.warehouse, copilot.parts.layer).principal(args.persona)
    try:
        answer = copilot.run_sql(args.text, principal) if args.sql else copilot.ask(args.text, principal)
    except CopilotError as error:
        write({"error": {"code": error.code, "message": messages.error_message(error.code), "details": error.details}})
        return 1
    write(summary(answer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
