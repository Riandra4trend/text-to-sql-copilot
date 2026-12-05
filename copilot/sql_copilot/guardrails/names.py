"""Table names: how a name in a statement resolves, and which names a statement may not define.

DuckDB resolves a name in FROM to a CTE when a CTE of that name is visible where the name stands and the name
carries no schema; otherwise the name reads the warehouse catalogue. The guardrails must decide this exactly as
DuckDB does, because a name that reaches the catalogue is checked against the allow-list and rewritten to the
user's columns and rows, while a reference to a CTE is not. Scope analysis (sqlglot) decides it for every
reference, with one correction: sqlglot lets the whole body of a recursive CTE see the CTE, while DuckDB lets only
the recursive term of a plain UNION see it. In the anchor, or under INTERSECT, EXCEPT or UNION BY NAME, the CTE's
own name reaches past it, so such a reference counts as a table here. A name that no CTE in the statement carries
is a table wherever it stands, whatever scope analysis says. Erring towards a table is always safe: a table is
either refused by the allow-list or narrowed by the rewrite.

Names of governed tables are reserved: a CTE, a derived table or an alias may not take one. A governed name in a
statement therefore always means the governed table, a user's CTE can never stand in for one, and the references
the scope rewrite injects, schema-qualified as ``main.orders``, read the catalogue whatever the statement defines.
Names are compared after normalisation, and the SQL that runs is generated from the normalised tree, so quoting
and case cannot make two names differ for DuckDB that are equal here.
"""

from __future__ import annotations

from sqlglot import exp
from sqlglot.optimizer.scope import Scope, traverse_scope

from .. import messages
from .model import Violation

CATALOGUE_SCHEMA = "main"


def catalogue_table(name: str) -> exp.Table:
    """A reference to a warehouse table that no CTE or alias in a statement can capture."""
    return exp.table_(name, db=CATALOGUE_SCHEMA)


def _within(node: exp.Expr, ancestor: exp.Expr) -> bool:
    current: exp.Expr | None = node
    while current is not None and current is not ancestor:
        current = current.parent
    return current is ancestor


def _definition(source: Scope, name: str) -> exp.CTE | None:
    """The CTE behind a scope that sqlglot lists as a CTE source: its body, or the anchor of a recursive one."""
    node: exp.Expr | None = source.expression
    while node is not None and not (isinstance(node, exp.CTE) and node.alias == name):
        node = node.parent
    return node if isinstance(node, exp.CTE) else None


def _sees_itself(definition: exp.CTE, table: exp.Table) -> bool:
    """A reference inside a CTE's own body reads the CTE only in the recursive term of a plain UNION."""
    clause = definition.parent
    body = definition.this
    return (
        isinstance(clause, exp.With)
        and bool(clause.args.get("recursive"))
        and isinstance(body, exp.Union)
        and not body.args.get("by_name")
        and _within(table, body.expression)
    )


def cte_definition(scope: Scope, table: exp.Table) -> exp.CTE | None:
    """The CTE a table reference reads, as DuckDB resolves it, or None when it reads the catalogue."""
    if table.db or table.catalog:
        return None
    source = scope.cte_sources.get(table.name)
    definition = _definition(source, table.name) if isinstance(source, Scope) else None
    if definition is None or (_within(table, definition) and not _sees_itself(definition, table)):
        return None
    return definition


def table_references(tree: exp.Expression) -> list[tuple[Scope, exp.Table]]:
    return [(scope, table) for scope in traverse_scope(tree) for table in scope.tables]


def base_tables(tree: exp.Expression) -> list[exp.Table]:
    """Every table reference that reads the catalogue rather than a CTE, each node once."""
    found = {id(table): table for scope, table in table_references(tree) if cte_definition(scope, table) is None}
    defined = {cte.alias for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if table.db or table.catalog or table.name not in defined:
            found.setdefault(id(table), table)
    return list(found.values())


def cte_bodies(tree: exp.Expression) -> dict[int, exp.Expression]:
    """The query behind each table reference that reads a CTE, keyed by the reference node's identity."""
    bodies: dict[int, exp.Expression] = {}
    for scope, table in table_references(tree):
        definition = cte_definition(scope, table)
        if definition is not None and isinstance(definition.this, exp.Expression):
            bodies[id(table)] = definition.this
    return bodies


def reused_table_names(tree: exp.Expression, governed: frozenset[str]) -> list[Violation]:
    """A CTE, a derived table or an alias may not take a governed table's name; ``orders AS orders`` is the table."""
    reused: set[str] = set()
    for alias in tree.find_all(exp.TableAlias):
        name = alias.name.lower()
        owner = alias.parent
        if name in governed and not (isinstance(owner, exp.Table) and owner.name.lower() == name):
            reused.add(name)
    return [Violation(rule=messages.RULE_TABLE_NAME_REUSED, subject=name) for name in sorted(reused)]
