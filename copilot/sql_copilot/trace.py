"""A stopwatch that records each pipeline stage, so every answer shows where its time went."""

from __future__ import annotations

import time

from .answer.model import TraceStep


class Clock:
    def __init__(self) -> None:
        self._started = time.perf_counter()
        self._last = self._started
        self.steps: list[TraceStep] = []

    def mark(self, stage: str, detail: str = "") -> None:
        now = time.perf_counter()
        self.steps.append(TraceStep(stage=stage, detail=detail, ms=round((now - self._last) * 1000, 2)))
        self._last = now

    @property
    def elapsed_ms(self) -> float:
        return round((time.perf_counter() - self._started) * 1000, 1)
