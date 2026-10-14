"""Daily order demand: weekday rhythm, the pre-Lebaran rush, the Lebaran holiday dip, December and growth.

The Lebaran (Idul Fitri) dates are the approximate public holiday dates for 1446 H and 1447 H. They shape the
synthetic data only; nothing downstream depends on them.
"""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

LEBARAN_DAYS = (date(2025, 3, 31), date(2026, 3, 20))
PRE_LEBARAN_DAYS = 28
PRE_LEBARAN_FACTOR = 1.35
LEBARAN_WEEK_FACTOR = 0.55
DECEMBER_FACTOR = 1.12
ANNUAL_GROWTH = 0.09
WEEKDAY_FACTOR = (1.15, 1.05, 1.0, 1.0, 0.95, 0.7, 0.25)
B2B_APP_SHARE_START = 0.20
B2B_APP_SHARE_GROWTH = 0.20
PHONE_SHARE = 0.15


def season_factor(day: date) -> float:
    for lebaran in LEBARAN_DAYS:
        if lebaran - timedelta(days=PRE_LEBARAN_DAYS) <= day < lebaran - timedelta(days=1):
            return PRE_LEBARAN_FACTOR
        if lebaran - timedelta(days=1) <= day <= lebaran + timedelta(days=6):
            return LEBARAN_WEEK_FACTOR
    return DECEMBER_FACTOR if day.month == 12 else 1.0


def growth_factor(day: date, start: date) -> float:
    return 1.0 + ANNUAL_GROWTH * ((day - start).days / 365.0)


def expected_orders(day: date, start: date, base: float, size: float) -> float:
    return base * size * WEEKDAY_FACTOR[day.weekday()] * season_factor(day) * growth_factor(day, start)


def poisson(rng: random.Random, mean: float) -> int:
    """Knuth's method, exact for the small means used here."""
    if mean <= 0:
        return 0
    limit = math.exp(-mean)
    count = 0
    product = rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def app_share(day: date, start: date, end: date) -> float:
    span = max((end - start).days, 1)
    return B2B_APP_SHARE_START + B2B_APP_SHARE_GROWTH * ((day - start).days / span)
