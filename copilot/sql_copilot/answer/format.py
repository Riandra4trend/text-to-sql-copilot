"""Numbers and dates in Indonesian or English, for headlines and explanations written by the engine.

Indonesian uses a dot for thousands and a comma for decimals (Rp 452,3 juta); English the reverse
(Rp 452.3 million). Rupiah stays "Rp" in both, because that is how the currency is written in Indonesia.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..semantic.model import EN, TLanguage

SCALES = {
    "id": ((1e12, "triliun"), (1e9, "miliar"), (1e6, "juta")),
    "en": ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")),
}
SHORT_MONTHS = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "id": ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"),
}
WEEK_OF = {"en": "week of {day}", "id": "minggu {day}"}


def _localise(text: str, language: TLanguage) -> str:
    if language == EN:
        return text
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


def grouped(value: float, language: TLanguage, decimals: int = 0) -> str:
    return _localise(f"{value:,.{decimals}f}", language)


def rupiah(value: float, language: TLanguage) -> str:
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    for threshold, word in SCALES[language]:
        if magnitude >= threshold:
            scaled = magnitude / threshold
            decimals = 2 if scaled < 10 else 1
            return f"{sign}Rp {_localise(f'{scaled:.{decimals}f}', language)} {word}"
    return f"{sign}Rp {grouped(magnitude, language)}"


def percent(value: float, language: TLanguage) -> str:
    return f"{_localise(f'{value * 100:.2f}', language)}%"


def measure_value(value: object, kind: str | None, language: TLanguage) -> str:
    if not isinstance(value, int | float):
        return str(value) if value is not None else "-"
    if kind == "idr":
        return rupiah(float(value), language)
    if kind == "percent":
        return percent(float(value), language)
    if kind in ("count", "units") or float(value).is_integer():
        return grouped(float(value), language)
    return grouped(float(value), language, 2)


def long_date(day: date, language: TLanguage, month_names: dict[TLanguage, tuple[str, ...]]) -> str:
    return f"{day.day} {month_names[language][day.month - 1]} {day.year}"


def bucket_end(value: str, grain: str | None) -> date:
    """The last day a time bucket covers, so a bucket the data has not finished can be recognised."""
    start = date.fromisoformat(value[:10])
    if grain == "week":
        return start + timedelta(days=6)
    if grain in ("month", "quarter", "year"):
        months = {"month": 1, "quarter": 3, "year": 12}[grain]
        index = start.year * 12 + start.month - 1 + months
        return date(index // 12, index % 12 + 1, 1) - timedelta(days=1)
    return start


def bucket(value: object, grain: str | None, language: TLanguage) -> str:
    if not isinstance(value, str):
        return str(value)
    try:
        day = date.fromisoformat(value[:10])
    except ValueError:
        return value
    month = SHORT_MONTHS[language][day.month - 1]
    labels = {
        "year": str(day.year),
        "quarter": f"Q{(day.month - 1) // 3 + 1} {day.year}",
        "month": f"{month} {day.year}",
        "week": WEEK_OF[language].format(day=f"{day.day} {month} {day.year}"),
    }
    return labels.get(grain or "", f"{day.day} {month} {day.year}")
