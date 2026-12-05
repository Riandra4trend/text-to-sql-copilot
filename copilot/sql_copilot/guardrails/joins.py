"""No unbounded cross joins: a join must link both sides, unless one side is provably small.

A CROSS JOIN, a comma join or a condition such as ON 1 = 1 links nothing, so it multiplies row counts. Such a
join passes only when one side is provably small from the shape of the query alone: an aggregate without GROUP
BY (exactly one row), a VALUES list or a LIMIT of a fixed row count within the bound. The compiler's
drill-across of two grand totals is the case this exists for. A NATURAL join links the columns both sides
share, which qualification makes explicit, so it counts as linked. A LATERAL subquery runs once per row on its
left, so it is linked when one of its own conditions compares an outer column with one of its columns, the
same test an ON clause gets. Joins with real conditions are left to the cost guard, which reads the plan's row
estimates. A join operand that names a CTE is judged by the CTE that DuckDB would read there (``names.py``), never
by another CTE of the same name elsewhere in the statement.
"""

from __future__ import annotations

from sqlglot import exp

from .. import messages
from .limit import literal_limit
from .model import Violation
from .names import cte_bodies

CROSS = "CROSS"


def _relation_query(relation: exp.Expression, ctes: dict[int, exp.Expression]) -> exp.Expression | None:
    if isinstance(relation, exp.Lateral):
        inner = relation.this
        return _relation_query(inner, ctes) if isinstance(inner, exp.Expression) else None
    if isinstance(relation, exp.Subquery):
        inner = relation.this
        return inner if isinstance(inner, exp.Expression) else None
    if isinstance(relation, exp.Table):
        return ctes.get(id(relation))
    if isinstance(relation, exp.Values):
        return relation
    return None


def is_bounded(relation: exp.Expression, ctes: dict[int, exp.Expression], bound: int) -> bool:
    query = _relation_query(relation, ctes)
    if query is None:
        return False
    if isinstance(query, exp.Values):
        return len(query.expressions) <= bound
    limit = literal_limit(query.args.get("limit"))
    if limit is not None and limit <= bound:
        return True
    if isinstance(query, exp.Select) and not query.args.get("group"):
        return any(projection.find(exp.AggFunc) for projection in query.expressions)
    return False


def _aliases(relation: exp.Expression) -> set[str]:
    alias = relation.alias_or_name
    return {alias} if alias else set()


def _column_tables(node: exp.Expr) -> set[str]:
    return {column.table for column in node.find_all(exp.Column) if column.table}


def _links_both_sides(join: exp.Join, left_aliases: set[str]) -> bool:
    if join.args.get("using"):
        return True
    condition = join.args.get("on")
    if condition is None:
        return False
    tables = _column_tables(condition)
    return bool(tables & _aliases(join.this)) and bool(tables & left_aliases)


def _lateral_links(relation: exp.Expression, left_aliases: set[str]) -> bool:
    """A correlated LATERAL subquery: some condition inside it ties a column on the left to one of its own."""
    if not isinstance(relation, exp.Lateral):
        return False
    inner = {node.alias_or_name for node in relation.this.find_all(exp.Table, exp.Subquery) if node.alias_or_name}
    outer = left_aliases - inner
    for condition in relation.find_all(exp.Predicate):
        if isinstance(condition, exp.SubqueryPredicate):
            continue
        tables = _column_tables(condition)
        if tables & outer and tables & inner:
            return True
    return False


def unbounded_joins(tree: exp.Expression, bound: int) -> list[Violation]:
    ctes = cte_bodies(tree)
    violations: list[Violation] = []
    for select in tree.find_all(exp.Select):
        source = select.args.get("from_") or select.args.get("from")
        if source is None:
            continue
        left = source.this
        left_aliases = _aliases(left)
        for join in select.args.get("joins") or []:
            kind = (join.args.get("kind") or "").upper()
            linked = _lateral_links(join.this, left_aliases) or (
                kind != CROSS and _links_both_sides(join, left_aliases)
            )
            if not linked and not (is_bounded(join.this, ctes, bound) or is_bounded(left, ctes, bound)):
                violations.append(Violation(rule=messages.RULE_UNBOUNDED_JOIN, subject=join.this.alias_or_name))
            left_aliases |= _aliases(join.this)
    return violations
