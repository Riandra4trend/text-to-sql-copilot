"""Warehouse tables. Columns the semantic layer does not declare (credit limits, manager e-mail addresses,
current product costs) exist on purpose: the copilot's allow-list must keep them out of every answer.

Business dates (``order_date``, ``return_date``) are the branch's local calendar date in WIB, WITA or WIT,
while ``ordered_at`` is the UTC instant, so "last month" means the same calendar days in every branch.
"""

from __future__ import annotations

BRANCHES = "branches"
PRODUCTS = "products"
CUSTOMERS = "customers"
ORDERS = "orders"
ORDER_LINES = "order_lines"
RETURNS = "returns"
WAREHOUSE_INFO = "warehouse_info"

COLUMNS: dict[str, tuple[tuple[str, str], ...]] = {
    BRANCHES: (
        ("branch_id", "INTEGER"),
        ("branch_code", "VARCHAR"),
        ("branch_name", "VARCHAR"),
        ("city", "VARCHAR"),
        ("province", "VARCHAR"),
        ("region", "VARCHAR"),
        ("timezone", "VARCHAR"),
        ("opened_on", "DATE"),
        ("manager_email", "VARCHAR"),
    ),
    PRODUCTS: (
        ("product_id", "INTEGER"),
        ("sku", "VARCHAR"),
        ("product_name", "VARCHAR"),
        ("category", "VARCHAR"),
        ("pack_size", "VARCHAR"),
        ("list_price", "DECIMAL(14,2)"),
        ("unit_cost", "DECIMAL(14,2)"),
    ),
    CUSTOMERS: (
        ("customer_id", "INTEGER"),
        ("customer_code", "VARCHAR"),
        ("segment", "VARCHAR"),
        ("home_branch_id", "INTEGER"),
        ("city", "VARCHAR"),
        ("joined_on", "DATE"),
        ("credit_limit", "DECIMAL(16,2)"),
    ),
    ORDERS: (
        ("order_id", "INTEGER"),
        ("order_number", "VARCHAR"),
        ("branch_id", "INTEGER"),
        ("customer_id", "INTEGER"),
        ("channel", "VARCHAR"),
        ("status", "VARCHAR"),
        ("ordered_at", "TIMESTAMP"),
        ("order_date", "DATE"),
    ),
    ORDER_LINES: (
        ("order_line_id", "INTEGER"),
        ("order_id", "INTEGER"),
        ("product_id", "INTEGER"),
        ("quantity", "INTEGER"),
        ("unit_price", "DECIMAL(14,2)"),
        ("discount_amount", "DECIMAL(14,2)"),
        ("line_amount", "DECIMAL(16,2)"),
        ("unit_cost", "DECIMAL(14,2)"),
    ),
    RETURNS: (
        ("return_id", "INTEGER"),
        ("return_number", "VARCHAR"),
        ("order_id", "INTEGER"),
        ("order_line_id", "INTEGER"),
        ("branch_id", "INTEGER"),
        ("product_id", "INTEGER"),
        ("return_date", "DATE"),
        ("quantity", "INTEGER"),
        ("refund_amount", "DECIMAL(16,2)"),
        ("reason", "VARCHAR"),
    ),
    WAREHOUSE_INFO: (
        ("key", "VARCHAR"),
        ("value", "VARCHAR"),
    ),
}

DATA_TABLES: tuple[str, ...] = (BRANCHES, PRODUCTS, CUSTOMERS, ORDERS, ORDER_LINES, RETURNS)


def create_table_sql(table: str) -> str:
    columns = ", ".join(f"{name} {kind} NOT NULL" for name, kind in COLUMNS[table])
    return f"CREATE TABLE {table} ({columns})"


def column_names(table: str) -> list[str]:
    return [name for name, _ in COLUMNS[table]]
