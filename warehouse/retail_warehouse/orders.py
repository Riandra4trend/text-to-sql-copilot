"""Orders, order lines and returns, streamed row by row so memory stays flat whatever the date range.

Three evaluation traps are planted on purpose, because a query can match the right answer by luck on data
without them:

* Cabang Jayapura opened in March 2026 and has no returns, so an inner join of sales to returns drops it
* returns arrive 1 to 21 days after the sale, often in the next month, so a return's date is not its sale's
* on the first day of every month Surabaya (WIB), Makassar (WITA) and Jayapura (WIT) receive an app order just
  after local midnight, which is still the previous day in UTC; ``order_date`` is the local business date
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .customers import Customer, CustomerPool
from .demand import PHONE_SHARE, app_share, expected_orders, poisson
from .pricing import prices_on, product_weight, round_hundred
from .reference import (
    B2B_APP,
    CANCELLED,
    COMPLETED,
    DEFAULT_RETURN_REASONS,
    FIELD_SALES,
    MINIMARKET,
    PHONE_ORDER,
    RETURN_CATEGORY_FACTOR,
    RETURN_REASON_WEIGHTS,
    SEGMENT_LINES,
    SEGMENT_QUANTITY,
    UTC_OFFSET_HOURS,
    VOLUME_DISCOUNT_SEGMENTS,
    Branch,
    Product,
)

Row = list[object]
Sink = Callable[[Row], None]

DISCOUNT_CHANCE = 0.18
DISCOUNT_RANGE = (0.02, 0.08)
NIGHT_APP_SHARE = 0.06
MIDNIGHT_TRAP_BRANCHES = frozenset({"SBY", "MKS", "JYP"})
NO_RETURN_BRANCHES = frozenset({"JYP"})
RETURN_LAG_DAYS = (1, 21)
MINIMARKET_RETURN_FACTOR = 1.3


@dataclass
class Sinks:
    orders: Sink
    lines: Sink
    returns: Sink


@dataclass(frozen=True)
class PlannedOrder:
    local_time: datetime
    customer: Customer
    channel: str


class OrderGenerator:
    def __init__(self, rng: random.Random, products: tuple[Product, ...], start: date, end: date) -> None:
        self._rng = rng
        self._products = products
        self._start = start
        self._end = end
        self._order_id = 0
        self._line_id = 0
        self._return_id = 0
        self._order_seq: Counter[tuple[str, str]] = Counter()
        self._return_seq: Counter[tuple[str, str]] = Counter()
        self.counts: Counter[str] = Counter()

    def _channel(self, day: date) -> str:
        app = app_share(day, self._start, self._end)
        roll = self._rng.random()
        return B2B_APP if roll < app else PHONE_ORDER if roll < app + PHONE_SHARE else FIELD_SALES

    def _local_time(self, day: date, channel: str) -> datetime:
        rng = self._rng
        hours = {FIELD_SALES: (8, 16), PHONE_ORDER: (7, 18)}.get(channel, (6, 22))
        if channel == B2B_APP and rng.random() < NIGHT_APP_SHARE:
            hours = (0, 1)
        return datetime.combine(day, time(rng.randint(*hours), rng.randint(0, 59), rng.randint(0, 59)))

    def plan_day(self, day: date, branch: Branch, pool: CustomerPool, base: float) -> Iterator[PlannedOrder]:
        if day < branch.opened_on:
            return iter(())
        planned: list[PlannedOrder] = []
        for _ in range(poisson(self._rng, expected_orders(day, self._start, base, branch.size))):
            customer = pool.pick(self._rng, day)
            if customer is not None:
                channel = self._channel(day)
                planned.append(PlannedOrder(self._local_time(day, channel), customer, channel))
        if day.day == 1 and branch.code in MIDNIGHT_TRAP_BRANCHES:
            trap_customer = pool.pick(self._rng, day)
            if trap_customer is not None:
                midnight = datetime.combine(day, time(0, 10 + self._rng.randint(0, 40)))
                planned.append(PlannedOrder(midnight, trap_customer, B2B_APP))
        return iter(sorted(planned, key=lambda order: order.local_time))

    def emit_order(self, planned: PlannedOrder, sinks: Sinks, cancel_rate: float, return_rate: float) -> None:
        branch = planned.customer.branch
        day = planned.local_time.date()
        self._order_id += 1
        month = day.strftime("%y%m")
        self._order_seq[(branch.code, month)] += 1
        status = CANCELLED if self._rng.random() < cancel_rate else COMPLETED
        utc = planned.local_time - timedelta(hours=UTC_OFFSET_HOURS[branch.timezone])
        number = f"SO-{branch.code}-{month}-{self._order_seq[(branch.code, month)]:05d}"
        sinks.orders(
            [
                self._order_id,
                number,
                branch.branch_id,
                planned.customer.customer_id,
                planned.channel,
                status,
                utc.isoformat(sep=" "),
                day.isoformat(),
            ]
        )
        self.counts["orders"] += 1
        self.counts[status] += 1
        for product in self._pick_products(planned.customer.segment):
            self._emit_line(planned, product, status, sinks, return_rate)

    def _pick_products(self, segment: str) -> list[Product]:
        low, high = SEGMENT_LINES[segment]
        wanted = self._rng.randint(low, high)
        weights = [product_weight(product, segment) for product in self._products]
        chosen: dict[int, Product] = {}
        while len(chosen) < wanted:
            product = self._rng.choices(self._products, weights=weights)[0]
            chosen.setdefault(product.product_id, product)
        return list(chosen.values())

    def _emit_line(self, planned: PlannedOrder, product: Product, status: str, sinks: Sinks, rate: float) -> None:
        rng = self._rng
        day = planned.local_time.date()
        segment = planned.customer.segment
        price, cost = prices_on(product, day)
        quantity = rng.randint(*SEGMENT_QUANTITY[segment])
        discount = 0
        if segment in VOLUME_DISCOUNT_SEGMENTS and rng.random() < DISCOUNT_CHANCE:
            discount = round_hundred(quantity * price * rng.uniform(*DISCOUNT_RANGE))
        amount = quantity * price - discount
        self._line_id += 1
        sinks.lines([self._line_id, self._order_id, product.product_id, quantity, price, discount, amount, cost])
        self.counts["order_lines"] += 1
        if status == COMPLETED and planned.customer.branch.code not in NO_RETURN_BRANCHES:
            factor = RETURN_CATEGORY_FACTOR.get(product.category, 0.8)
            factor *= MINIMARKET_RETURN_FACTOR if segment == MINIMARKET else 1.0
            if rng.random() < rate * factor:
                self._emit_return(planned, product, quantity, amount, sinks)

    def _emit_return(self, planned: PlannedOrder, product: Product, sold: int, amount: int, sinks: Sinks) -> None:
        rng = self._rng
        returned_on = planned.local_time.date() + timedelta(days=rng.randint(*RETURN_LAG_DAYS))
        if returned_on > self._end:
            return
        branch = planned.customer.branch
        quantity = rng.randint(1, max(1, sold // 2))
        refund = round(amount * quantity / sold)
        reasons = RETURN_REASON_WEIGHTS.get(product.category, DEFAULT_RETURN_REASONS)
        reason = rng.choices([name for name, _ in reasons], weights=[weight for _, weight in reasons])[0]
        month = returned_on.strftime("%y%m")
        self._return_seq[(branch.code, month)] += 1
        self._return_id += 1
        number = f"RT-{branch.code}-{month}-{self._return_seq[(branch.code, month)]:04d}"
        sinks.returns(
            [
                self._return_id,
                number,
                self._order_id,
                self._line_id,
                branch.branch_id,
                product.product_id,
                returned_on.isoformat(),
                quantity,
                refund,
                reason,
            ]
        )
        self.counts["returns"] += 1
