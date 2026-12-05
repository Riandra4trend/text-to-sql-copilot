"""Prompts that show a model only the slice of the schema a question needs, and only what the role may see.

The model receives table and column descriptions, many-to-one joins, measure definitions with their filters
and date columns, and a few member values for the dimensions in the slice. It never receives result rows,
and on a retry it receives only the parser's or the database's error text, never a guardrail's reasoning.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from pydantic import BaseModel, ConfigDict

from ..access import Principal
from ..nlp.retrieval import SchemaSlice
from ..semantic.layer import SemanticLayer
from ..semantic.members import MemberIndex
from .adapter import LlmPrompt

MAX_MEMBERS = 15
RULES = """You write one DuckDB SELECT statement that answers a business question about a retail distributor.
Rules:
- Use only the tables and columns listed below, and name the columns you need instead of SELECT *.
- Give every CTE, subquery and table alias a name of its own; a table's name is reserved for that table.
- Reply with exactly one SELECT statement in a ```sql block and nothing else.
- Business dates are order_date and return_date (the branch's local date); never derive dates from ordered_at.
- Use the measure definitions exactly as written, including their filters and their date columns.
- Aggregate sales lines and returns separately, then join the totals; never join the raw lines.
- Add LIMIT only when the question asks for a number of rows; the system caps every result.
- Today is {as_of}. Data runs from {first} to {last}."""


class FailedAttempt(BaseModel):
    model_config = ConfigDict(frozen=True)

    sql: str
    feedback: str


def _tables(layer: SemanticLayer, slice_: SchemaSlice, role: str) -> list[str]:
    visible = layer.visible_columns(role)
    lines = []
    for name in slice_.entities:
        entity = layer.entity(name)
        lines.append(f"TABLE {entity.name} -- {entity.description}")
        lines += [
            f"  {column.name} {column.type} -- {column.description}"
            for column in entity.columns
            if column.name in visible[name]
        ]
    joins = [
        f"  {edge.source}.{edge.source_column} = {edge.target}.{edge.target_column} (many to one)"
        for edge in layer.joins
        if edge.source in slice_.entities and edge.target in slice_.entities
    ]
    return [*lines, "JOINS:", *joins]


def _measures(layer: SemanticLayer, slice_: SchemaSlice) -> list[str]:
    lines = ["MEASURES:"]
    for name in slice_.measures:
        for measure in dict.fromkeys((*layer.base_measures(name), layer.measure(name))):
            if measure.formula:
                lines.append(f"  {measure.name} = {measure.formula} -- {measure.definition.en}")
                continue
            filters = " AND ".join(f"{item.column} = '{item.equals}'" for item in measure.filters)
            where = f" WHERE {filters}" if filters else ""
            lines.append(
                f"  {measure.name} = {(measure.aggregation or '').upper()}({measure.entity}.{measure.expression})"
                f"{where}; dated by {measure.time} -- {measure.definition.en}"
            )
    return lines


def _members(layer: SemanticLayer, slice_: SchemaSlice, members: MemberIndex) -> list[str]:
    lines = ["VALUES:"]
    for name in slice_.dimensions:
        values = members.values.get(name, ())[:MAX_MEMBERS]
        if values:
            lines.append(f"  {layer.dimension(name).column}: " + ", ".join(f"'{value}'" for value in values))
    return lines


def build_prompt(
    question: str,
    question_key: str,
    context: tuple[SemanticLayer, SchemaSlice, MemberIndex],
    principal: Principal,
    dates: tuple[date, date, date],
    failures: Sequence[FailedAttempt] = (),
) -> LlmPrompt:
    layer, slice_, members = context
    as_of, first, last = dates
    system = "\n".join(
        [
            RULES.format(as_of=as_of.isoformat(), first=first.isoformat(), last=last.isoformat()),
            *_tables(layer, slice_, principal.role),
            *_measures(layer, slice_),
            *_members(layer, slice_, members),
        ]
    )
    user = [f"Question: {question}"]
    for failure in failures:
        user += [
            "Your previous SQL:",
            f"```sql\n{failure.sql}\n```",
            f"failed with: {failure.feedback}",
            "Write a corrected statement.",
        ]
    return LlmPrompt(system=system, user="\n".join(user), question_key=question_key, attempt=len(failures))
