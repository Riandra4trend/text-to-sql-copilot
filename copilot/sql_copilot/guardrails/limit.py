"""A mandatory LIMIT on the outermost query: added when missing, lowered when above the cap.

The cap protects the browser and the network, not the warehouse: summing a year of sales reads every line of
that year whatever the LIMIT says. Reading cost is the cost guard's job.

Only a whole number of rows counts as a requested limit. ``LIMIT 50 PERCENT``, ``WITH TIES`` or a subquery can
return any number of rows, so each is replaced by the cap, and the SQL shown as executed always carries a row
count within it.
"""

from __future__ import annotations

from sqlglot import exp

from .. import messages
from ..semantic.layer import DIALECT
from .model import Notice, notice

PERCENT = "PERCENT"
WITH_TIES = "WITH TIES"
UNKNOWN = "?"


def _count(limit: exp.Expression) -> exp.Expression | None:
    value = limit.args.get("expression") if isinstance(limit, exp.Limit) else limit.args.get("count")
    return value if isinstance(value, exp.Expression) else None


def _option(limit: exp.Expression, name: str) -> bool:
    options = limit.args.get("limit_options")
    return isinstance(options, exp.LimitOptions) and bool(options.args.get(name))


def literal_limit(limit: exp.Expression | None) -> int | None:
    """The row count of a LIMIT or FETCH clause, or None when it is not a fixed whole number of rows."""
    if not isinstance(limit, exp.Limit | exp.Fetch) or _option(limit, "percent") or _option(limit, "with_ties"):
        return None
    value = _count(limit)
    return int(value.this) if isinstance(value, exp.Literal) and value.is_int else None


def _requested_text(limit: exp.Expression) -> str:
    value = _count(limit)
    words = [value.sql(dialect=DIALECT) if value is not None else UNKNOWN]
    words += [PERCENT] if _option(limit, "percent") else []
    words += [WITH_TIES] if _option(limit, "with_ties") else []
    return " ".join(words)


def enforce_limit(tree: exp.Expression, cap: int) -> tuple[exp.Expression, Notice | None, str | None]:
    limit = tree.args.get("limit")
    requested = literal_limit(limit)
    if requested is not None and requested <= cap:
        return tree, None, None
    capped: exp.Expression = tree
    if isinstance(tree, exp.Select | exp.SetOperation):
        tree.set("limit", None)
        capped = tree.limit(cap)
    if limit is None:
        return capped, notice(messages.NOTICE_LIMIT_ADDED, limit=cap), f"LIMIT {cap}"
    shown = str(requested) if requested is not None else _requested_text(limit)
    return capped, notice(messages.NOTICE_LIMIT_LOWERED, requested=shown, limit=cap), f"LIMIT {cap}"
