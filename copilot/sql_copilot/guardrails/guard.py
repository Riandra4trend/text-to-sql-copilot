"""One pipeline for every statement, whoever wrote it: the planner, a language model or the user.

Order matters. The raw tree is judged first (one query, nothing that writes, no table functions, no CTE or alias
that takes a governed table's name, allowed tables and functions); columns are then resolved against the role's
schema, and every column must be read by name; joins are checked on the resolved tree; and only a statement that
passed all of that is rewritten (each table it reads narrowed to the role's visible columns and, for a scoped
user, to their rows) and capped.
"""

from __future__ import annotations

from sqlglot import exp
from sqlglot.optimizer.normalize_identifiers import normalize_identifiers
from sqlglot.optimizer.scope import traverse_scope

from .. import messages
from ..access import Principal
from ..semantic.catalog import Catalog
from ..semantic.layer import DIALECT, SemanticLayer
from .allowlist import function_violations, table_violations
from .columns import has_star_projection, qualify_for_role, unnamed_columns
from .joins import unbounded_joins
from .limit import enforce_limit
from .model import GuardedQuery, Notice, notice
from .names import base_tables, reused_table_names
from .rls import secure_relations
from .statement import forbidden_nodes, parse_single_query, refuse, table_functions


def _lineage(tree: exp.Expression) -> tuple[list[str], list[str]]:
    tables = base_tables(tree)
    found = {id(table) for table in tables}
    columns: set[str] = set()
    for scope in traverse_scope(tree):
        for column in scope.columns:
            origin = scope.sources.get(column.table)
            if isinstance(origin, exp.Table) and id(origin) in found:
                columns.add(f"{origin.name}.{column.name}")
    return sorted({table.name for table in tables}), sorted(columns)


class Guardrails:
    def __init__(self, layer: SemanticLayer, catalog: Catalog) -> None:
        self._layer = layer
        self._catalog = catalog
        self._tables = frozenset(entity.name for entity in layer.entities)
        self.limits = layer.access.guardrails

    def check(self, sql: str, principal: Principal) -> GuardedQuery:
        tree = normalize_identifiers(parse_single_query(sql), dialect=DIALECT)
        violations = forbidden_nodes(tree) + table_functions(tree)
        if not violations:
            violations += reused_table_names(tree, self._tables)
            violations += table_violations(tree, self._tables) + function_violations(tree)
        if violations:
            raise refuse(violations, sql)
        star = has_star_projection(tree)
        visible = self._layer.column_types(principal.role)
        qualified, hidden = qualify_for_role(tree, visible, self._catalog)
        violations = hidden + unnamed_columns(qualified) + unbounded_joins(qualified, self.limits.bounded_rows)
        if violations:
            raise refuse(violations, sql)
        tables, columns = _lineage(qualified)
        notices: list[Notice] = []
        if star:
            outer = qualified if isinstance(qualified, exp.Select) else qualified.find(exp.Select)
            notices.append(notice(messages.NOTICE_STAR_EXPANDED, count=len(outer.expressions) if outer else 0))
        names = {name: tuple(columns_.keys()) for name, columns_ in visible.items()}
        secured, scoped, conditions = secure_relations(qualified, self._layer, principal, names)
        if scoped:
            notices.append(notice(messages.NOTICE_ROW_SCOPE, scope=principal.scope_label, tables=", ".join(scoped)))
        capped, limit_notice, limit_text = enforce_limit(secured, self.limits.max_rows)
        if limit_notice:
            notices.append(limit_notice)
        return GuardedQuery(
            original_sql=sql,
            sql=capped.sql(dialect=DIALECT, pretty=True),
            notices=tuple(notices),
            tables=tuple(tables),
            columns=tuple(columns),
            scoped_tables=tuple(scoped),
            injected=(*conditions, *([limit_text] if limit_text else [])),
        )
