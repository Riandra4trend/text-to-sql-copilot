"""Expression helpers for the compiler: derived measures from formulas, and keys across joined totals."""

from __future__ import annotations

from collections.abc import Callable

import sqlglot
from sqlglot import exp

from ..semantic.layer import DIALECT, SemanticLayer


def first_present(columns: list[exp.Column]) -> exp.Expression:
    """The key of the totals joined so far: with one side it is that column, with more the first non-null."""
    return columns[0] if len(columns) == 1 else exp.Coalesce(this=columns[0], expressions=columns[1:])


def derive(layer: SemanticLayer, name: str, resolve: Callable[[str], exp.Expression]) -> exp.Expression:
    measure = layer.measure(name)
    if measure.formula is None:
        return resolve(name)
    tree = sqlglot.parse_one(measure.formula, read=DIALECT)
    tree = tree.transform(lambda node: resolve(node.name) if isinstance(node, exp.Column) else node)
    return tree.transform(
        lambda node: (
            exp.Div(this=node.this, expression=exp.Nullif(this=node.expression, expression=exp.Literal.number(0)))
            if isinstance(node, exp.Div)
            else node
        )
    )
