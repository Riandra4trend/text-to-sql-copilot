"""What physically exists in the warehouse, read once from ``information_schema``.

The catalogue lets the guardrails tell two failures apart: a column that does not exist anywhere (a model's
typo, worth a retry with feedback) and a column that exists but is not allowed (a refusal, final).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..errors import SemanticModelError
from ..execution.warehouse import Warehouse
from .layer import SemanticLayer

COLUMNS_SQL = (
    "SELECT table_name, column_name, data_type FROM information_schema.columns "
    "WHERE table_schema = 'main' ORDER BY table_name, ordinal_position"
)


@dataclass(frozen=True)
class Catalog:
    tables: dict[str, dict[str, str]]

    def has_table(self, table: str) -> bool:
        return table in self.tables

    def has_column(self, column: str) -> bool:
        return any(column in columns for columns in self.tables.values())

    def has_table_column(self, table: str, column: str) -> bool:
        return column in self.tables.get(table, {})


def read_catalog(warehouse: Warehouse) -> Catalog:
    tables: dict[str, dict[str, str]] = {}
    for table, column, kind in warehouse.query(COLUMNS_SQL):
        tables.setdefault(str(table), {})[str(column)] = str(kind)
    return Catalog(tables)


def check_layer_against_catalog(layer: SemanticLayer, catalog: Catalog) -> None:
    """Every declared column must exist in the warehouse, or the layer would promise data it cannot read."""
    problems = [
        f"{entity.name}.{column.name} is declared but not in the warehouse"
        for entity in layer.entities
        for column in entity.columns
        if not catalog.has_table_column(entity.name, column.name)
    ]
    if problems:
        raise SemanticModelError(details=problems)
