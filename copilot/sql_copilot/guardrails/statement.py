"""Statement checks on the syntax tree: one statement, a query at the root, nothing that writes anywhere in it.

String checks are fooled by comments, quoting and dialect quirks, so the statement is parsed in DuckDB's
dialect and judged by node type. The whole tree is walked, not just the root: a DELETE inside a WITH clause or
a SELECT ... INTO is still a write, and a table function such as read_csv is still file access.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError

from .. import messages
from ..errors import SqlRefusedError, SqlSyntaxError
from ..semantic.layer import DIALECT
from .model import Violation

FORBIDDEN_NODE_NAMES = (
    "Insert",
    "Update",
    "Delete",
    "Merge",
    "Drop",
    "Create",
    "Alter",
    "TruncateTable",
    "Command",
    "Pragma",
    "Copy",
    "Set",
    "Use",
    "Transaction",
    "Commit",
    "Rollback",
    "Attach",
    "Detach",
    "Install",
    "Into",
    "Describe",
    "LoadData",
    "Grant",
    "Revoke",
    "Cache",
    "Uncache",
    "Refresh",
    "Kill",
    "Summarize",
    "Export",
    "Analyze",
)
FORBIDDEN_NODES: tuple[type[exp.Expression], ...] = tuple(
    getattr(exp, name) for name in FORBIDDEN_NODE_NAMES if hasattr(exp, name)
)
QUERY_ROOTS: tuple[type[exp.Expression], ...] = (exp.Select, exp.SetOperation)


def refuse(violations: list[Violation], sql: str) -> SqlRefusedError:
    return SqlRefusedError(details={"violations": [v.public() for v in violations], "sql": sql})


def parse_single_query(sql: str) -> exp.Expression:
    if not sql.strip():
        raise refuse([Violation(rule=messages.RULE_EMPTY_STATEMENT)], sql)
    try:
        statements = [tree for tree in sqlglot.parse(sql, read=DIALECT) if tree is not None]
    except (ParseError, TokenError) as error:
        detail = getattr(error, "errors", None) or [{}]
        first = detail[0] if isinstance(detail, list) and detail else {}
        position = {"line": first.get("line"), "column": first.get("col")} if isinstance(first, dict) else {}
        raise SqlSyntaxError(details=position, feedback=str(error)) from error
    if not statements:
        raise refuse([Violation(rule=messages.RULE_EMPTY_STATEMENT)], sql)
    if len(statements) > 1:
        raise refuse([Violation(rule=messages.RULE_MULTIPLE_STATEMENTS, subject=str(len(statements)))], sql)
    tree = statements[0]
    while isinstance(tree, exp.Subquery):
        tree = tree.this
    if not isinstance(tree, QUERY_ROOTS):
        raise refuse([Violation(rule=messages.RULE_NOT_A_QUERY, subject=type(tree).__name__.upper())], sql)
    return tree


def forbidden_nodes(tree: exp.Expression) -> list[Violation]:
    found = {type(node).__name__.upper() for node in tree.walk() if isinstance(node, FORBIDDEN_NODES)}
    return [Violation(rule=messages.RULE_FORBIDDEN_OPERATION, subject=name) for name in sorted(found)]


def table_functions(tree: exp.Expression) -> list[Violation]:
    """A FROM clause that calls a function (read_csv, query, range) instead of naming a table."""
    found = {
        (node.this.sql_name() if not isinstance(node.this, exp.Anonymous) else node.this.name).upper()
        for node in tree.find_all(exp.Table)
        if isinstance(node.this, exp.Func)
    }
    return [Violation(rule=messages.RULE_FORBIDDEN_OPERATION, subject=name) for name in sorted(found)]
