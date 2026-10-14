"""The semantic layer: loading, cross-reference validation, join paths, role visibility and members."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from sql_copilot.errors import SemanticModelError
from sql_copilot.semantic.catalog import Catalog, check_layer_against_catalog
from sql_copilot.semantic.erd import build_erd
from sql_copilot.semantic.loader import DEFAULT_FOLDER, load_semantic_layer
from sql_copilot.semantic.members import build_member_index, short_name


def broken_copy(tmp_path: Path, file: str, old: str, new: str) -> Path:
    folder = tmp_path / "semantic"
    shutil.copytree(DEFAULT_FOLDER, folder)
    path = folder / file
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return folder


def test_the_shipped_layer_loads(layer):
    assert {e.name for e in layer.entities} == {"order_lines", "orders", "returns", "branches", "products", "customers"}
    assert len(layer.measures) == 11
    assert all(measure.owner.team for measure in layer.measures)


@pytest.mark.parametrize(
    ("file", "old", "new", "problem"),
    [
        (
            "metrics.yaml",
            "formula: gross_sales - returns_amount",
            "formula: gross_sales - refunds",
            "not a base measure",
        ),
        ("metrics.yaml", "expression: line_amount\n", "expression: line_total\n", "order_lines.line_total"),
        (
            "entities.yaml",
            "references: orders.order_id}",
            "references: orders.order_number}",
            "must reference a primary key",
        ),
        ("metrics.yaml", "column: branches.branch_name", "column: branches.branch_title", "unknown column"),
        ("entities.yaml", "visible_to: [analyst]}", "visible_to: [auditor]}", "unknown role auditor"),
        (
            "entities.yaml",
            "description: Customer key}",
            "description: Customer key, visible_to: [analyst]}",
            "must be visible to every role",
        ),
    ],
)
def test_broken_references_are_reported_by_name(tmp_path, file, old, new, problem):
    with pytest.raises(SemanticModelError) as raised:
        load_semantic_layer(broken_copy(tmp_path, file, old, new))
    assert any(problem in item for item in raised.value.details)


def test_a_misspelt_field_is_a_validation_error(tmp_path):
    folder = broken_copy(tmp_path, "metrics.yaml", "aggregation: sum\n", "agregation: sum\n")
    with pytest.raises(SemanticModelError):
        load_semantic_layer(folder)


def test_join_paths_follow_many_to_one_edges_only(layer):
    assert [e.target for e in layer.join_path("order_lines", "customers")] == ["orders", "customers"]
    assert [e.target for e in layer.join_path("returns", "branches")] == ["branches"]
    assert layer.join_path("branches", "orders") is None
    assert layer.join_path("orders", "order_lines") is None


def test_derived_measures_expand_to_their_base_measures(layer):
    assert [m.name for m in layer.base_measures("net_revenue")] == ["gross_sales", "returns_amount"]
    assert [m.name for m in layer.base_measures("average_order_value")] == ["gross_sales", "order_count"]
    assert layer.measure_entities("active_customers") == ("order_lines", "orders")


def test_cost_columns_and_gross_profit_are_for_analysts_only(layer):
    assert "unit_cost" in layer.visible_columns("analyst")["order_lines"]
    assert "unit_cost" not in layer.visible_columns("branch_manager")["order_lines"]
    assert layer.measure_visible(layer.measure("gross_profit"), "analyst")
    assert not layer.measure_visible(layer.measure("gross_profit"), "regional_manager")


def test_the_layer_matches_the_warehouse_catalogue(layer, parts):
    check_layer_against_catalog(layer, parts.catalog)
    assert parts.catalog.has_table_column("customers", "credit_limit")
    assert layer.entity("customers").column("credit_limit") is None


def test_a_declared_column_missing_from_the_warehouse_is_an_error(layer, parts):
    tables = {name: dict(columns) for name, columns in parts.catalog.tables.items()}
    del tables["orders"]["order_date"]
    with pytest.raises(SemanticModelError) as raised:
        check_layer_against_catalog(layer, Catalog(tables))
    assert raised.value.details == ["orders.order_date is declared but not in the warehouse"]


def test_members_come_from_the_warehouse_with_governed_synonyms(parts):
    phrases = parts.members.phrases
    assert phrases[("jkt",)].value == "Jakarta"
    assert phrases[("cabang", "bandung")].dimension == "branch"
    assert phrases[("online",)].value == "Aplikasi B2B"
    assert phrases[("beras", "premium")].value == "Beras Premium 5 kg"
    assert len(parts.members.values["branch"]) == 12


def test_product_short_names_drop_pack_sizes_and_must_be_unique(layer):
    assert short_name(("telur", "ayam", "isi", "30")) == ("telur", "ayam")
    assert short_name(("deterjen", "bubuk", "1", "8", "kg")) == ("deterjen", "bubuk")
    index = build_member_index(layer, {"product": ["Susu Bubuk 400 g", "Susu Bubuk 800 g", "Sampo 340 ml"]})
    assert ("susu", "bubuk") not in index.phrases
    assert index.phrases[("sampo",)].value == "Sampo 340 ml"


def test_erd_marks_hidden_columns_and_row_policies(layer):
    erd = build_erd(layer)
    entities = {entity.name: entity for entity in erd.entities}
    assert entities["order_lines"].row_policy == "order_id via orders"
    assert entities["products"].row_policy is None
    cost = next(c for c in entities["order_lines"].columns if c.name == "unit_cost")
    assert cost.visible_to == ("analyst",)
    assert len(erd.relations) == 9
    assert all(r.cardinality == "many_to_one" for r in erd.relations)
