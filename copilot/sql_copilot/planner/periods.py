"""Periods: relative words resolved against the as-of date, and explicit dates, months, quarters and years.

The as-of date is the first day without data. Periods "to date" (this month, this year, the last 7 days) end
on the day before it, the last day with data; closed periods (last month, a named month, a year) keep their
calendar bounds, so an empty tail is shown as empty rather than silently shortened.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from pydantic import BaseModel, ConfigDict

from ..semantic.model import TimeSpec

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
Q_TOKEN = re.compile(r"^q([1-4])$")
YEAR_RANGE = (2000, 2099)


class DateRange(BaseModel):
    model_config = ConfigDict(frozen=True)

    start: date
    end: date
    label_en: str
    label_id: str


class PeriodSpan(BaseModel):
    model_config = ConfigDict(frozen=True)

    start_index: int
    end_index: int
    period: DateRange


def month_start(day: date) -> date:
    return day.replace(day=1)


def month_end(day: date) -> date:
    following = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
    return following - timedelta(days=1)


def add_months(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def quarter_start(day: date) -> date:
    return date(day.year, 3 * ((day.month - 1) // 3) + 1, 1)


def _labelled(start: date, end: date, en: str, id_: str) -> DateRange:
    return DateRange(start=start, end=end, label_en=en, label_id=id_)


def resolve_relative(name: str, as_of: date, en: str, id_: str) -> DateRange:
    yesterday = as_of - timedelta(days=1)
    monday = as_of - timedelta(days=as_of.weekday())
    this_quarter = quarter_start(as_of)
    bounds: dict[str, tuple[date, date]] = {
        "today": (as_of, as_of),
        "yesterday": (yesterday, yesterday),
        "this_week": (monday, yesterday),
        "last_week": (monday - timedelta(days=7), monday - timedelta(days=1)),
        "this_month": (month_start(as_of), yesterday),
        "last_month": (add_months(as_of, -1), month_start(as_of) - timedelta(days=1)),
        "this_quarter": (this_quarter, yesterday),
        "last_quarter": (add_months(this_quarter, -3), this_quarter - timedelta(days=1)),
        "this_year": (date(as_of.year, 1, 1), yesterday),
        "last_year": (date(as_of.year - 1, 1, 1), date(as_of.year - 1, 12, 31)),
        "last_7_days": (as_of - timedelta(days=7), yesterday),
        "last_30_days": (as_of - timedelta(days=30), yesterday),
        "last_90_days": (as_of - timedelta(days=90), yesterday),
        "last_12_months": (add_months(as_of, -12), month_start(as_of) - timedelta(days=1)),
    }
    start, end = bounds[name]
    return _labelled(start, end, en, id_)


class ExplicitParser:
    """Finds explicit periods in a token list; each span records the tokens it consumed."""

    def __init__(self, time: TimeSpec, as_of: date) -> None:
        self._as_of = as_of
        self._months = {word: number for number, words in time.months.items() for word in words}
        self._names = time.month_names
        self._quarter_words = frozenset(time.quarter_words)
        self._prefixes = frozenset(time.period_prefixes)
        self._range_words = frozenset(time.range_words)

    def _month_label(self, month: int, year: int) -> tuple[str, str]:
        return f"{self._names['en'][month - 1]} {year}", f"{self._names['id'][month - 1]} {year}"

    def _default_year(self, month: int) -> int:
        return self._as_of.year if month <= self._as_of.month else self._as_of.year - 1

    @staticmethod
    def _year(token: str | None) -> int | None:
        if token is None or not token.isdigit():
            return None
        value = int(token)
        return value if YEAR_RANGE[0] <= value <= YEAR_RANGE[1] else None

    def _at(self, tokens: list[str], index: int) -> tuple[int, DateRange] | None:
        token = tokens[index]
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        if ISO_DATE.match(token):
            day = date.fromisoformat(token)
            return index + 1, _labelled(day, day, day.isoformat(), day.isoformat())
        if token.isdigit() and 1 <= int(token) <= 31 and following in self._months:
            month = self._months[following]
            year = self._year(tokens[index + 2] if index + 2 < len(tokens) else None)
            stop = index + 3 if year else index + 2
            day = date(year or self._default_year(month), month, int(token))
            en, id_ = self._month_label(month, day.year)
            return stop, _labelled(day, day, f"{day.day} {en}", f"{day.day} {id_}")
        if token in self._months:
            month = self._months[token]
            year = self._year(following)
            first = date(year or self._default_year(month), month, 1)
            return (index + 2 if year else index + 1), _labelled(
                first, month_end(first), *self._month_label(month, first.year)
            )
        return self._quarter_or_year(tokens, index)

    def _quarter_or_year(self, tokens: list[str], index: int) -> tuple[int, DateRange] | None:
        token = tokens[index]
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        quarter, stop = None, index
        if match := Q_TOKEN.match(token):
            quarter, stop = int(match.group(1)), index + 1
        elif token in self._quarter_words and following is not None:
            number = ROMAN.get(following) or (
                int(following) if following.isdigit() and 1 <= int(following) <= 4 else None
            )
            quarter, stop = number, index + 2
        if quarter:
            year = self._year(tokens[stop] if stop < len(tokens) else None)
            current = (self._as_of.month - 1) // 3 + 1
            chosen = year or (self._as_of.year if quarter <= current else self._as_of.year - 1)
            start = date(chosen, 3 * (quarter - 1) + 1, 1)
            label = f"Q{quarter} {chosen}"
            return (stop + 1 if year else stop), _labelled(
                start, add_months(start, 3) - timedelta(days=1), label, label
            )
        if (year := self._year(token)) is not None:
            return index + 1, _labelled(date(year, 1, 1), date(year, 12, 31), str(year), str(year))
        return None

    def _merge(self, first: DateRange, last: DateRange) -> DateRange:
        """A range such as "januari sampai maret 2025": the first part borrows the year of the last."""
        start = first.start
        if start > last.end:
            start = start.replace(year=last.end.year if start.month <= last.end.month else last.end.year - 1)
        first_en, first_id = self._month_label(start.month, start.year)
        last_en, last_id = self._month_label(last.end.month, last.end.year)
        return _labelled(start, last.end, f"{first_en} to {last_en}", f"{first_id} sampai {last_id}")

    def find(self, tokens: list[str]) -> list[PeriodSpan]:
        spans: list[PeriodSpan] = []
        index = 0
        while index < len(tokens):
            found = self._at(tokens, index)
            if found is None:
                index += 1
                continue
            stop, period = found
            start = index - 1 if index > 0 and tokens[index - 1] in self._prefixes else index
            if spans and spans[-1].end_index == start - 2 and tokens[start - 1] in self._range_words:
                previous = spans.pop()
                period = self._merge(previous.period, period)
                start = previous.start_index
            spans.append(PeriodSpan(start_index=start, end_index=stop - 1, period=period))
            index = stop
        return spans
