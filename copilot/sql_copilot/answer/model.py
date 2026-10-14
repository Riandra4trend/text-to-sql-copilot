"""The answer a question receives: the table, a chart suggestion, the SQL and everything behind them."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from ..guardrails.model import CostEstimate, Notice
from ..nlp.retrieval import RetrievedItem
from ..planner.periods import DateRange
from ..planner.plan import MatchedTerm, MemberFilter
from ..semantic.model import TLanguage

TProvenance = Literal["planner", "model", "user"]
PLANNER: TProvenance = "planner"
MODEL: TProvenance = "model"
USER: TProvenance = "user"
TChartKind = Literal["kpi", "bar", "line", "table"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class AnswerColumn(Frozen):
    name: str
    label: str
    kind: str
    format: str | None = None
    role: str | None = None


class ChartSpec(Frozen):
    kind: TChartKind
    x: str | None = None
    y: tuple[str, ...] = ()
    series: str | None = None
    reason: str


class LineageMeasure(Frozen):
    name: str
    label: str
    definition: str
    formula: str
    owner: str
    contact: str


class Lineage(Frozen):
    measures: tuple[LineageMeasure, ...] = ()
    dimensions: tuple[str, ...] = ()
    tables: tuple[str, ...] = ()
    columns: tuple[str, ...] = ()
    period: DateRange | None = None
    filters: tuple[MemberFilter, ...] = ()


class AttemptRecord(Frozen):
    sql: str
    error_code: str | None = None


class TraceStep(Frozen):
    stage: str
    detail: str
    ms: float


class Answer(Frozen):
    question: str
    normalised: str
    language: TLanguage
    provenance: TProvenance
    provenance_label: str
    sql: str
    original_sql: str
    injected: tuple[str, ...]
    columns: tuple[AnswerColumn, ...]
    rows: tuple[tuple[Any, ...], ...]
    row_count: int
    truncated: bool
    chart: ChartSpec
    headline: str | None
    explanation: tuple[str, ...]
    lineage: Lineage
    scope: str
    notices: tuple[Notice, ...]
    cost: CostEstimate
    retrieval: tuple[RetrievedItem, ...] = ()
    terms: tuple[MatchedTerm, ...] = ()
    attempts: tuple[AttemptRecord, ...] = ()
    trace: tuple[TraceStep, ...] = ()
    cached: bool
    as_of: date
    data_through: date
    elapsed_ms: float
