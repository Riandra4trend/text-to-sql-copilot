"""Pseudonymous customers per branch, and a weighted pick among those who had joined by a given day.

A customer is a code such as ``PLG-BDG-0042`` with a segment and a join date. There are no names, addresses
or contact details anywhere in the warehouse.
"""

from __future__ import annotations

import random
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import accumulate

from .reference import SEGMENT_CREDIT_LIMIT, SEGMENT_ORDER_WEIGHT, SEGMENT_SHARE, Branch

EARLIEST_JOIN = date(2019, 1, 1)
LATE_JOINER_SHARE = 0.25
FOUNDING_CUSTOMERS = 10
NEW_BRANCH_RAMP_DAYS = 120
CREDIT_STEP = 500_000


@dataclass(frozen=True)
class Customer:
    customer_id: int
    code: str
    segment: str
    branch: Branch
    joined_on: date
    credit_limit: int


@dataclass(frozen=True)
class CustomerPool:
    """Customers of one branch sorted by join date, with cumulative order weights for a fast weighted pick."""

    customers: tuple[Customer, ...]
    joined: tuple[date, ...]
    cumulative: tuple[float, ...]

    def pick(self, rng: random.Random, day: date) -> Customer | None:
        eligible = bisect_right(self.joined, day)
        if eligible == 0:
            return None
        target = rng.random() * self.cumulative[eligible - 1]
        return self.customers[min(bisect_left(self.cumulative, target), eligible - 1)]


def _random_day(rng: random.Random, first: date, last: date) -> date:
    return first + timedelta(days=rng.randint(0, max((last - first).days, 0)))


def _segment(rng: random.Random) -> str:
    return rng.choices(list(SEGMENT_SHARE), weights=list(SEGMENT_SHARE.values()))[0]


def _join_date(rng: random.Random, branch: Branch, index: int, start: date, end: date) -> date:
    if branch.opened_on >= start:
        if index < FOUNDING_CUSTOMERS:
            return branch.opened_on
        return _random_day(rng, branch.opened_on, branch.opened_on + timedelta(days=NEW_BRANCH_RAMP_DAYS))
    if rng.random() < LATE_JOINER_SHARE:
        return _random_day(rng, start, end - timedelta(days=14))
    return _random_day(rng, max(branch.opened_on, EARLIEST_JOIN), start - timedelta(days=1))


def build_customers(
    rng: random.Random, branches: tuple[Branch, ...], per_branch: int, start: date, end: date
) -> dict[int, CustomerPool]:
    pools: dict[int, CustomerPool] = {}
    next_id = 1
    for branch in branches:
        count = max(FOUNDING_CUSTOMERS + 2, round(per_branch * branch.size))
        made: list[Customer] = []
        for index in range(count):
            segment = _segment(rng)
            low, high = SEGMENT_CREDIT_LIMIT[segment]
            credit = round(rng.randint(low, high) / CREDIT_STEP) * CREDIT_STEP
            code = f"PLG-{branch.code}-{index + 1:04d}"
            joined = _join_date(rng, branch, index, start, end)
            made.append(Customer(next_id, code, segment, branch, joined, credit))
            next_id += 1
        ordered = tuple(sorted(made, key=lambda customer: (customer.joined_on, customer.customer_id)))
        weights = [SEGMENT_ORDER_WEIGHT[customer.segment] for customer in ordered]
        pools[branch.branch_id] = CustomerPool(ordered, tuple(c.joined_on for c in ordered), tuple(accumulate(weights)))
    return pools
