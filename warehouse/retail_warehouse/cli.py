"""``copilot-seed``: build the synthetic warehouse file."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from sql_copilot.logs import configure_logging

from .config import DEFAULT_END, DEFAULT_SEED, DEFAULT_START, SeedConfig
from .seed import build_warehouse

SERVICE = "copilot-seed"
DEFAULT_OUT = Path("data") / "warehouse.duckdb"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=SERVICE, description="Build the synthetic retail warehouse")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_logging(SERVICE, "INFO")
    args = parse_args(argv)
    build_warehouse(args.out, SeedConfig(seed=args.seed, start=args.start, end=args.end))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
