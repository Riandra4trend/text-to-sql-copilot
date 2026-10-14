"""Headline and explanation, written by code from the plan and the rows, in the question's language.

Nothing here calls a model: the explanation is built from the measures, filters, period and scope the query
actually used, so the words can never drift from the SQL, and result rows never reach a provider.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

from ..messages import phrase
from ..planner.plan import ASC, Plan
from ..semantic.layer import SemanticLayer
from ..semantic.model import TLanguage
from .format import bucket, bucket_end, long_date, measure_value
from .model import AnswerColumn, ChartSpec


def _value(row: Sequence[Any], columns: Sequence[AnswerColumn], name: str) -> Any:
    return row[[column.name for column in columns].index(name)]


def _column(columns: Sequence[AnswerColumn], name: str) -> AnswerColumn:
    return next(column for column in columns if column.name == name)


def headline(
    columns: Sequence[AnswerColumn],
    rows: Sequence[Sequence[Any]],
    chart: ChartSpec,
    ascending: bool,
    language: TLanguage,
    grain: str | None,
    data_through: date | None = None,
) -> str | None:
    if not rows:
        return phrase(language, "empty")
    if chart.kind == "kpi":
        measure = _column(columns, chart.y[0])
        value = _value(rows[0], columns, measure.name)
        if value is None:
            return phrase(language, "empty")
        return phrase(language, "kpi", measure=measure.label, value=measure_value(value, measure.format, language))
    if chart.kind == "bar" and chart.x:
        return _leader(columns, rows, chart, ascending, language)
    if chart.kind == "line" and chart.x and chart.series is None:
        return _trend(columns, rows, chart, language, (grain, data_through))
    return None


def _leader(
    columns: Sequence[AnswerColumn],
    rows: Sequence[Sequence[Any]],
    chart: ChartSpec,
    ascending: bool,
    language: TLanguage,
) -> str | None:
    measure = _column(columns, chart.y[0])
    numeric = [row for row in rows if isinstance(_value(row, columns, measure.name), int | float)]
    ordered = sorted(numeric, key=lambda row: _value(row, columns, measure.name), reverse=not ascending)
    if not ordered:
        return None

    def show(row: Sequence[Any]) -> str:
        return measure_value(_value(row, columns, measure.name), measure.format, language)

    runner = ""
    if len(ordered) > 1:
        runner = phrase(language, "runner", name=_value(ordered[1], columns, chart.x or ""), value=show(ordered[1]))
    return phrase(
        language,
        "lowest" if ascending else "leader",
        leader=_value(ordered[0], columns, chart.x or ""),
        value=show(ordered[0]),
        runner=runner,
    )


def _trend(
    columns: Sequence[AnswerColumn],
    rows: Sequence[Sequence[Any]],
    chart: ChartSpec,
    language: TLanguage,
    period: tuple[str | None, date | None],
) -> str | None:
    """The latest bucket and its change; a bucket the data does not yet cover is skipped, not compared."""
    grain, data_through = period
    measure = _column(columns, chart.y[0])
    points = sorted(
        ((str(_value(row, columns, chart.x or "")), _value(row, columns, measure.name)) for row in rows),
        key=lambda point: point[0],
    )
    points = [point for point in points if isinstance(point[1], int | float)]
    if not points:
        return None
    key = "latest"
    if data_through is not None and len(points) > 1 and bucket_end(points[-1][0], grain) > data_through:
        points, key = points[:-1], "latest_full"
    change = ""
    if len(points) > 1 and points[-2][1]:
        ratio = (points[-1][1] - points[-2][1]) / abs(points[-2][1])
        change = phrase(
            language,
            "change_up" if ratio >= 0 else "change_down",
            pct=measure_value(abs(ratio), "percent", language),
            previous=bucket(points[-2][0], grain, language),
        )
    title = _column(columns, chart.x or "").label
    return phrase(
        language,
        key,
        grain=title.lower(),
        grain_title=title,
        bucket=bucket(points[-1][0], grain, language),
        value=measure_value(points[-1][1], measure.format, language),
        change=change,
    )


def _join(items: Sequence[str], language: TLanguage) -> str:
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} {phrase(language, 'and')} {items[-1]}"


def explain_plan(plan: Plan, layer: SemanticLayer, scope: str, data_range: tuple[date, date]) -> tuple[str, ...]:
    language = plan.language
    names = layer.time.month_names
    measures = [layer.measure(name).label.text(language) for name in plan.measures]
    groups = [layer.dimension(name).label.text(language).lower() for name in plan.dimensions]
    groups += (
        [next(g.label.text(language).lower() for g in layer.time.grains if g.name == plan.grain)] if plan.grain else []
    )
    parts = [_join(measures, language)]
    if groups:
        parts.append(f"{phrase(language, 'by')} {_join(groups, language)}")
    if plan.period:
        label = plan.period.label_en if language == "en" else plan.period.label_id
        parts.append(
            phrase(
                language,
                "for_period",
                period=label,
                start=long_date(plan.period.start, language, names),
                end=long_date(plan.period.end, language, names),
            )
        )
    else:
        parts.append(
            phrase(
                language,
                "all_dates",
                start=long_date(data_range[0], language, names),
                end=long_date(data_range[1], language, names),
            )
        )
    if plan.filters:
        filters = [
            f"{layer.dimension(f.dimension).label.text(language).lower()} {_join(list(f.values), language)}"
            for f in plan.filters
        ]
        parts[-1] += ", " + phrase(language, "filtered", filters="; ".join(filters))
    if plan.ranked:
        key = "bottom" if plan.direction == ASC else "top"
        parts[-1] += ", " + phrase(language, key, count=plan.top_n, measure=measures[0].lower())
    sentences = [" ".join(parts) + "."]
    for name in plan.measures:
        measure = layer.measure(name)
        sentences.append(
            phrase(
                language, "definition", label=measure.label.text(language), definition=measure.definition.text(language)
            )
            + " "
            + phrase(language, "owner", team=measure.owner.team)
        )
    sentences.append(phrase(language, "scope", scope=scope))
    return tuple(sentences)


def explain_sql(language: TLanguage, source: str | None, tables: Sequence[str], scope: str) -> tuple[str, ...]:
    listed = _join(list(tables), language) or "-"
    first = (
        phrase(language, "user_sql", tables=listed)
        if source is None
        else phrase(language, "model_sql", source=source, tables=listed)
    )
    return (first, phrase(language, "scope", scope=scope))
