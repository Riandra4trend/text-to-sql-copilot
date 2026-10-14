"""``copilot-eval``: run the evaluation and write the report as JSON.

By default the planner runs alone, with no model, so the report measures what the rule-based path answers by
itself. ``--llm`` adds the OpenAI-compatible model from the environment and refuses to start without a key;
it is never part of CI.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from ..engine import build_copilot
from ..errors import ModelUnavailableError
from ..logs import configure_logging
from ..personas import load_personas
from ..settings import EngineSettings
from .dataset import DEFAULT_GUARDRAILS, DEFAULT_QUESTIONS, load_cases, load_guardrail_cases
from .runner import run_evaluation

SERVICE = "copilot-eval"
PLANNER_MODE = "planner"
MODEL_MODE = "planner+model"
log = logging.getLogger("copilot.eval")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=SERVICE, description="Measure execution accuracy on the gold questions")
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--guardrails", type=Path, default=DEFAULT_GUARDRAILS)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--llm", action="store_true", help="also use the configured OpenAI-compatible model")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_logging(SERVICE, "INFO")
    args = parse_args(argv)
    settings = EngineSettings.from_env()
    if args.warehouse is not None:
        settings = settings.model_copy(update={"warehouse_path": args.warehouse})
    if args.llm:
        settings = settings.model_copy(update={"llm_provider": "openai_compatible"})
        try:
            copilot = build_copilot(settings)
        except ModelUnavailableError:
            log.error("model evaluation needs LLM_BASE_URL, LLM_MODEL and LLM_API_KEY")
            return 2
    else:
        copilot = build_copilot(settings, llm=None, use_settings_llm=False)
    personas = load_personas(copilot.parts.warehouse, copilot.parts.layer)
    report = run_evaluation(
        copilot,
        personas,
        load_cases(args.questions),
        load_guardrail_cases(args.guardrails),
        MODEL_MODE if args.llm else PLANNER_MODE,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report.model_dump(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log.info("evaluation written", extra={"out": str(args.out), **report.summary.model_dump()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
