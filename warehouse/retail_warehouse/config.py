"""Seed configuration. The defaults build the demo warehouse that the evaluation and the screenshots use."""

from __future__ import annotations

from datetime import date, timedelta

from pydantic import BaseModel, Field, model_validator

DEFAULT_SEED = 2026
DEFAULT_START = date(2025, 1, 1)
DEFAULT_END = date(2026, 10, 13)


class SeedConfig(BaseModel):
    seed: int = DEFAULT_SEED
    start: date = DEFAULT_START
    end: date = DEFAULT_END
    orders_per_branch_day: float = Field(default=8.0, gt=0.0, le=100.0)
    customers_per_branch: int = Field(default=85, ge=5, le=2000)
    cancel_rate: float = Field(default=0.04, ge=0.0, le=0.5)
    base_return_rate: float = Field(default=0.045, ge=0.0, le=0.5)

    @model_validator(mode="after")
    def _check_range(self) -> SeedConfig:
        if self.end < self.start:
            raise ValueError("end must not be before start")
        return self

    @property
    def as_of(self) -> date:
        """The first day without data: relative periods such as "last month" are counted from here."""
        return self.end + timedelta(days=1)
