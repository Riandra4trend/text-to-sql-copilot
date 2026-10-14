"""Allow-lists for tables and functions, decided on the syntax tree before any column is resolved.

Only tables declared in the semantic layer, in the main schema, may be read. Every function call must be on the
allow-list; operators such as AND, and predicates such as EXISTS, are functions to sqlglot but not here.
Columns are resolved per role in ``columns.py``.
"""

from __future__ import annotations

from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

from .. import messages
from .model import Violation

ALLOWED_SCHEMAS = frozenset({"", "main"})
ALLOWED_FUNCTIONS = frozenset(
    {
        "ABS",
        "ANY_VALUE",
        "APPROX_DISTINCT",
        "ARRAY_AGG",
        "AVG",
        "CASE",
        "CAST",
        "CEIL",
        "COALESCE",
        "CONCAT",
        "CONCAT_WS",
        "CORR",
        "COUNT",
        "COUNT_IF",
        "CUME_DIST",
        "CURRENT_DATE",
        "DATEDIFF",
        "DATE_ADD",
        "DATE_DIFF",
        "DATE_FROM_PARTS",
        "DATE_PART",
        "DATE_SUB",
        "DATE_TRUNC",
        "DATETRUNC",
        "DAY",
        "DAY_OF_MONTH",
        "DAY_OF_WEEK",
        "DAY_OF_YEAR",
        "DENSE_RANK",
        "EXP",
        "EXTRACT",
        "FIRST",
        "FIRST_VALUE",
        "FLOOR",
        "GREATEST",
        "GROUP_CONCAT",
        "IF",
        "LAG",
        "LAST",
        "LAST_DAY",
        "LAST_VALUE",
        "LEAD",
        "LEAST",
        "LEFT",
        "LENGTH",
        "LN",
        "LOG",
        "LOWER",
        "MAX",
        "MEDIAN",
        "MIN",
        "MOD",
        "MONTH",
        "NTH_VALUE",
        "NTILE",
        "NULLIF",
        "PERCENT_RANK",
        "PERCENTILE_CONT",
        "PERCENTILE_DISC",
        "POW",
        "POWER",
        "QUARTER",
        "RANK",
        "REPLACE",
        "RIGHT",
        "ROUND",
        "ROW_NUMBER",
        "SIGN",
        "SPLIT_PART",
        "SQRT",
        "STARTS_WITH",
        "STDDEV",
        "STDDEV_POP",
        "STDDEV_SAMP",
        "STRFTIME",
        "SUBSTRING",
        "SUM",
        "TIME_TO_STR",
        "TIMESTAMP_TRUNC",
        "TRIM",
        "TRY_CAST",
        "UPPER",
        "VARIANCE",
        "VARIANCE_POP",
        "WEEK",
        "WEEK_OF_YEAR",
        "YEAR",
    }
)


def function_name(node: exp.Func) -> str:
    return (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).upper()


OPERATORS = (exp.Connector, exp.Binary, exp.Unary, exp.SubqueryPredicate)


def function_violations(tree: exp.Expression) -> list[Violation]:
    """Every function call must be on the allow-list; operators and subquery predicates are not calls."""
    names = {
        function_name(node)
        for node in tree.find_all(exp.Func)
        if not isinstance(node, OPERATORS) and not isinstance(node.parent, exp.Table)
    }
    return [
        Violation(rule=messages.RULE_FUNCTION_NOT_ALLOWED, subject=name) for name in sorted(names - ALLOWED_FUNCTIONS)
    ]


def base_tables(tree: exp.Expression) -> list[exp.Table]:
    """Table nodes that name a real table (not a CTE), found by scope analysis on normalised identifiers."""
    found: list[exp.Table] = []
    for scope in traverse_scope(tree):
        found += [source for source in scope.sources.values() if isinstance(source, exp.Table)]
    return found


def table_violations(tree: exp.Expression, allowed: frozenset[str]) -> list[Violation]:
    refused: set[str] = set()
    for table in base_tables(tree):
        qualifier = ".".join(part for part in (table.catalog, table.db) if part)
        if table.db not in ALLOWED_SCHEMAS or table.catalog or table.name not in allowed:
            refused.add(f"{qualifier}.{table.name}" if qualifier else table.name)
    return [Violation(rule=messages.RULE_TABLE_NOT_ALLOWED, subject=name) for name in sorted(refused)]
