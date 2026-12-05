"""Row-level security and column projection as a syntax-tree rewrite, never as a prompt instruction.

After validation, every reference to a base table, for every role, is replaced by a subquery under the same
alias that projects only the role's visible columns the query uses. Whatever way a statement reads a relation,
even one the checks did not foresee, the relation holds no hidden column. When the principal is scoped and the
table has a row policy, the subquery is also filtered to the principal's branches. Rewriting each reference,
rather than adding one outer WHERE, covers CTEs, subqueries, unions and self-joins, and keeps a LEFT JOIN a LEFT
JOIN. References are found the way DuckDB resolves names (``names.py``), so an upper-case ORDERS, a schema-qualified
main.orders or a recursive CTE's anchor cannot slip past the filter, and a CTE is never taken for a table.

Every table the rewrite itself names is schema-qualified (``FROM main.orders``), including the key subquery that
scopes order lines through their orders. DuckDB resolves a schema-qualified name in the catalogue only, so no CTE
or alias in the statement can capture an injected reference, even one the reserved-name check did not refuse. A
TABLESAMPLE moves inside with the table, and a PIVOT stays on the relation and is given every visible column,
because a PIVOT groups by all the columns it receives.
"""

from __future__ import annotations

from sqlglot import exp

from ..access import Principal
from ..semantic.layer import DIALECT, SemanticLayer
from ..semantic.model import RowPolicySpec
from .names import base_tables, catalogue_table


def _scope_condition(column: exp.Column, branch_ids: tuple[int, ...]) -> exp.Expression:
    if not branch_ids:
        return exp.false()
    return column.isin(*(exp.Literal.number(branch_id) for branch_id in sorted(branch_ids)))


def _policy_filter(layer: SemanticLayer, policy: RowPolicySpec, branch_ids: tuple[int, ...]) -> exp.Expression:
    if policy.via is None:
        return _scope_condition(exp.column(policy.column or ""), branch_ids)
    parent = layer.row_policy(policy.via.table)
    parent_filter = _policy_filter(layer, parent, branch_ids) if parent else exp.true()
    keys = exp.select(exp.column(policy.via.key)).from_(catalogue_table(policy.via.table)).where(parent_filter)
    return exp.In(this=exp.column(policy.via.column), query=exp.Subquery(this=keys))


def _root_column(layer: SemanticLayer, policy: RowPolicySpec) -> str:
    parent = layer.row_policy(policy.via.table) if policy.via else None
    return _root_column(layer, parent) if parent else policy.column or ""


def _used_columns(tree: exp.Expression) -> dict[str, set[str]]:
    used: dict[str, set[str]] = {}
    for column in tree.find_all(exp.Column):
        if column.table:
            used.setdefault(column.table, set()).add(column.name)
    return used


def _projection(table: exp.Table, visible: tuple[str, ...], used: set[str]) -> tuple[str, ...]:
    """The visible columns the query uses; every visible column under a PIVOT; the key when it uses none."""
    if table.args.get("pivots"):
        return visible
    chosen = tuple(name for name in visible if name in used)
    return chosen or visible[:1]


def _source(table: exp.Table) -> exp.Table:
    inner = catalogue_table(table.name)
    sample = table.args.get("sample")
    if sample is not None:
        inner.set("sample", sample)
    return inner


def secured_relation(table: exp.Table, columns: tuple[str, ...], condition: exp.Expression | None) -> exp.Subquery:
    inner = exp.select(*(exp.column(name) for name in columns)).from_(_source(table))
    if condition is not None:
        inner = inner.where(condition)
    relation = exp.Subquery(this=inner, alias=exp.TableAlias(this=exp.to_identifier(table.alias_or_name)))
    pivots = table.args.get("pivots")
    if pivots:
        relation.set("pivots", pivots)
    return relation


def secure_relations(
    tree: exp.Expression, layer: SemanticLayer, principal: Principal, visible: dict[str, tuple[str, ...]]
) -> tuple[exp.Expression, list[str], list[str]]:
    """Return the rewritten tree, the tables filtered to the principal's rows and the scope conditions injected."""
    scoped: list[str] = []
    conditions: list[str] = []
    used = _used_columns(tree)
    branch_ids = principal.branch_ids or ()
    for table in base_tables(tree):
        policy = layer.row_policy(table.name) if principal.is_scoped else None
        condition = _policy_filter(layer, policy, branch_ids) if policy else None
        columns = _projection(table, visible[table.name], used.get(table.alias_or_name, set()))
        table.replace(secured_relation(table, columns, condition))
        if policy is None:
            continue
        text = _scope_condition(exp.column(_root_column(layer, policy)), branch_ids).sql(dialect=DIALECT)
        if text not in conditions:
            conditions.append(text)
        if table.name not in scoped:
            scoped.append(table.name)
    return tree, scoped, conditions
