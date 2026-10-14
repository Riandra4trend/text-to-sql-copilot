"""What the planner understood: a plan it can compile, or a handover that names what it could not read."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..semantic.model import TGrain, TLanguage
from .periods import DateRange

TDirection = Literal["desc", "asc"]
DESC: TDirection = "desc"
ASC: TDirection = "asc"


class MatchedTerm(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    kind: str
    target: str
    value: str = ""


class MemberFilter(BaseModel):
    model_config = ConfigDict(frozen=True)

    dimension: str
    values: tuple[str, ...]


class Plan(BaseModel):
    model_config = ConfigDict(frozen=True)

    measures: tuple[str, ...]
    dimensions: tuple[str, ...] = ()
    grain: TGrain | None = None
    period: DateRange | None = None
    filters: tuple[MemberFilter, ...] = ()
    direction: TDirection | None = None
    top_n: int | None = None
    language: TLanguage
    terms: tuple[MatchedTerm, ...] = ()

    @property
    def ranked(self) -> bool:
        return self.top_n is not None and (bool(self.dimensions) or self.grain is not None)


class Handover(BaseModel):
    """The planner declines: these words or this combination are not something it compiles."""

    model_config = ConfigDict(frozen=True)

    reason: str
    words: tuple[str, ...] = ()
    terms: tuple[MatchedTerm, ...] = ()
