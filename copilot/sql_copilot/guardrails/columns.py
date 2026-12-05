"""Columns, decided on the qualified syntax tree: every column a statement reads must be visible and named.

Columns are checked by qualifying the tree against the role's visible schema, so every reference is resolved
the way DuckDB would resolve it (aliases, CTEs, USING, unqualified names). A column that resolves only against
the full warehouse catalogue exists but is hidden from the role: that is a refusal. A column that resolves
nowhere is a mistake, reported with feedback so a model can correct it.

A check by name sees only columns that are named, and DuckDB can read a column without naming it: a table or
alias used as a value is a struct of every physical column (``SELECT c FROM customers c``, ``p['unit_cost']``,
``(p).unit_cost``, ``ARRAY_AGG(c)``), ``#7`` is the seventh column, ``* LIKE 'credit%'`` is a pattern the
schema cannot expand, and ``customers AS c(a, b, ...)`` renames columns by position. Each of these is refused.
The relation rewrite in ``rls.py`` is the second line: the tables a query reads hold only the role's visible
columns anyway.
"""

from __future__ import annotations

from sqlglot import exp
from sqlglot.errors import OptimizeError
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope

from .. import messages
from ..errors import UnknownReferenceError
from ..semantic.catalog import Catalog
from ..semantic.layer import DIALECT
from .model import Violation
from .names import base_tables

STAR = "*"


def has_star_projection(tree: exp.Expression) -> bool:
    for select in tree.find_all(exp.Select):
        for projection in select.expressions:
            if isinstance(projection, exp.Star) or (
                isinstance(projection, exp.Column) and isinstance(projection.this, exp.Star)
            ):
                return True
    return False


def _schema(tables: dict[str, dict[str, str]]) -> dict[str, object]:
    return {name: dict(columns) for name, columns in tables.items()}


def _table_sources(tree: exp.Expression) -> list[tuple[str, exp.Table, list[exp.Column]]]:
    """Each alias that stands for a base table, with the columns read through it in that scope."""
    found = {id(table) for table in base_tables(tree)}
    sources: list[tuple[str, exp.Table, list[exp.Column]]] = []
    for scope in traverse_scope(tree):
        for alias, source in scope.sources.items():
            if isinstance(source, exp.Table) and id(source) in found:
                sources.append((alias, source, [column for column in scope.columns if column.table == alias]))
    return sources


def _hidden_columns(tree: exp.Expression, visible: dict[str, dict[str, str]]) -> list[str]:
    return sorted(
        {
            f"{source.name}.{column.name}"
            for _, source, columns in _table_sources(tree)
            for column in columns
            if column.name not in visible.get(source.name, {})
        }
    )


def qualify_for_role(
    tree: exp.Expression, visible: dict[str, dict[str, str]], catalog: Catalog
) -> tuple[exp.Expression, list[Violation]]:
    """Qualify against the role's schema; on failure find out whether the column is hidden or unknown."""
    try:
        return qualify(tree.copy(), schema=_schema(visible), dialect=DIALECT, quote_identifiers=False), []
    except OptimizeError as role_error:
        try:
            full = qualify(tree.copy(), schema=_schema(catalog.tables), dialect=DIALECT, quote_identifiers=False)
        except OptimizeError as error:
            raise UnknownReferenceError(details={"reason": str(error).split(".")[0]}, feedback=str(error)) from error
        hidden = _hidden_columns(full, visible)
        if not hidden:
            raise UnknownReferenceError(
                details={"reason": str(role_error).split(".")[0]}, feedback=str(role_error)
            ) from role_error
        return full, [Violation(rule=messages.RULE_COLUMN_NOT_ALLOWED, subject=name) for name in hidden]


def _table_names(tree: exp.Expression) -> dict[str, str]:
    """The table behind each alias, so a refusal names ``customers`` rather than ``c``."""
    names: dict[str, str] = {}
    for alias, source, _ in _table_sources(tree):
        names.setdefault(alias, source.name)
    return names


def _star_subject(star: exp.Star) -> str | None:
    """None for COUNT(*) and for the star of an unexpanded ``t.*``, which is reported as its column."""
    parent = star.parent
    if isinstance(parent, exp.Count | exp.Column):
        return None
    return parent.sql(dialect=DIALECT) if parent is not None and not isinstance(parent, exp.Select) else STAR


def _unnamed_subject(node: exp.Expr, tables: dict[str, str]) -> str | None:
    if isinstance(node, exp.TableColumn):
        return tables.get(node.name, node.name)
    if isinstance(node, exp.PositionalColumn):
        return node.sql(dialect=DIALECT)
    if isinstance(node, exp.Column) and isinstance(node.this, exp.Star):
        return node.sql(dialect=DIALECT)
    if isinstance(node, exp.Star):
        return _star_subject(node)
    return None


def unnamed_columns(tree: exp.Expression) -> list[Violation]:
    """Refuse every read of a column that does not name it, on a tree already qualified for the role."""
    tables = _table_names(tree)
    subjects = {subject for node in tree.walk() if (subject := _unnamed_subject(node, tables)) is not None}
    for table in base_tables(tree):
        alias = table.args.get("alias")
        if isinstance(alias, exp.TableAlias) and alias.columns:
            subjects.add(table.name)
    return [Violation(rule=messages.RULE_COLUMN_NOT_NAMED, subject=subject) for subject in sorted(subjects)]
