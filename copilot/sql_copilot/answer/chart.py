"""Rule-based chart suggestion from the shape of the result, never from a model.

One number is a KPI; a date column is a line over time (split into series by one short text column); one
text column against numbers is a ranked bar chart; anything wider stays a table, which is never wrong.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .. import messages
from .model import AnswerColumn, ChartSpec

MAX_BARS = 40
MAX_SERIES = 6
MAX_LINES = 3
NUMBER = "number"
TIME_KINDS = frozenset({"date", "timestamp"})
TEXT = "text"


def suggest_chart(columns: Sequence[AnswerColumn], rows: Sequence[Sequence[Any]]) -> ChartSpec:
    numbers = [column.name for column in columns if column.kind == NUMBER and column.role != "dimension"]
    times = [column.name for column in columns if column.kind in TIME_KINDS]
    texts = [column.name for column in columns if column.kind == TEXT]
    if not rows or not numbers:
        return ChartSpec(kind="table", reason=messages.CHART_REASONS[messages.CHART_TABLE_NO_NUMBERS])
    if len(rows) == 1 and not times and not texts:
        return ChartSpec(kind="kpi", y=tuple(numbers[:MAX_LINES]), reason=messages.CHART_REASONS[messages.CHART_KPI])
    if len(times) == 1 and len(texts) <= 1:
        series = texts[0] if texts else None
        index = [column.name for column in columns].index(series) if series else -1
        distinct = {row[index] for row in rows} if series else set()
        if len(distinct) <= MAX_SERIES:
            return ChartSpec(
                kind="line",
                x=times[0],
                y=tuple(numbers[: 1 if series else MAX_LINES]),
                series=series,
                reason=messages.CHART_REASONS[messages.CHART_LINE],
            )
    if len(texts) == 1 and not times and len(rows) <= MAX_BARS:
        return ChartSpec(kind="bar", x=texts[0], y=(numbers[0],), reason=messages.CHART_REASONS[messages.CHART_BAR])
    return ChartSpec(kind="table", reason=messages.CHART_REASONS[messages.CHART_TABLE_WIDE])
