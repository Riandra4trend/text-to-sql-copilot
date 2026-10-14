"""The semantic layer as typed, immutable objects. ``loader.py`` reads the YAML files into these and checks
every cross reference, so the rest of the pipeline can trust a measure's entity, a dimension's column and a
join's keys without checking again.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

TLanguage = Literal["en", "id"]
TAggregation = Literal["sum", "count_distinct", "count", "avg", "min", "max"]
TFormat = Literal["idr", "count", "units", "percent"]
TGrain = Literal["day", "week", "month", "quarter", "year"]
EN: TLanguage = "en"
ID: TLanguage = "id"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Label(Frozen):
    en: str
    id: str

    def text(self, language: TLanguage) -> str:
        return self.en if language == EN else self.id


class ColumnSpec(Frozen):
    name: str
    type: str
    description: str
    references: str | None = None
    visible_to: tuple[str, ...] | None = None


class EntitySpec(Frozen):
    name: str
    kind: Literal["fact", "dimension"]
    alias: str
    label: Label
    description: str
    primary_key: str
    synonyms: tuple[str, ...] = ()
    columns: tuple[ColumnSpec, ...]

    def column(self, name: str) -> ColumnSpec | None:
        return next((column for column in self.columns if column.name == name), None)


class Owner(Frozen):
    team: str
    contact: str


class MeasureFilter(Frozen):
    column: str
    equals: str


class MeasureSpec(Frozen):
    name: str
    label: Label
    kind: Literal["base", "derived"]
    entity: str | None = None
    aggregation: TAggregation | None = None
    expression: str | None = None
    filters: tuple[MeasureFilter, ...] = ()
    time: str | None = None
    formula: str | None = None
    format: TFormat
    owner: Owner
    definition: Label
    synonyms: tuple[str, ...]
    visible_to: tuple[str, ...] | None = None


class DimensionSpec(Frozen):
    name: str
    label: Label
    column: str
    synonyms: tuple[str, ...]
    members: bool = False
    member_synonyms: dict[str, tuple[str, ...]] = {}

    @property
    def entity(self) -> str:
        return self.column.split(".", 1)[0]

    @property
    def column_name(self) -> str:
        return self.column.split(".", 1)[1]


class GrainSpec(Frozen):
    name: TGrain
    label: Label
    synonyms: tuple[str, ...]


class PeriodSpec(Frozen):
    name: str
    label: Label
    synonyms: tuple[str, ...]


class TimeSpec(Frozen):
    grains: tuple[GrainSpec, ...]
    trend_words: tuple[str, ...]
    default_trend_grain: TGrain
    periods: tuple[PeriodSpec, ...]
    months: dict[int, tuple[str, ...]]
    month_names: dict[TLanguage, tuple[str, ...]]
    quarter_words: tuple[str, ...]
    period_prefixes: tuple[str, ...]
    range_words: tuple[str, ...]


class RoleSpec(Frozen):
    name: str
    label: Label
    row_scope: Literal["all", "branches"]


class ViaSpec(Frozen):
    column: str
    table: str
    key: str


class RowPolicySpec(Frozen):
    table: str
    column: str | None = None
    via: ViaSpec | None = None


class GuardrailLimits(Frozen):
    max_rows: int
    max_estimated_rows: int
    timeout_seconds: float
    bounded_rows: int
    max_retries: int


class AccessSpec(Frozen):
    roles: tuple[RoleSpec, ...]
    row_policies: tuple[RowPolicySpec, ...]
    guardrails: GuardrailLimits


class RankingSpec(Frozen):
    desc: tuple[str, ...]
    asc: tuple[str, ...]
    count_suffixes: tuple[str, ...]
    implied_measures: dict[str, str]


class LanguageSpec(Frozen):
    abbreviations: dict[str, str]
    suffixes: tuple[str, ...]
    fillers: dict[TLanguage, tuple[str, ...]]
    qualifiers: tuple[str, ...] = ()
    ranking: RankingSpec
    number_words: dict[str, int]
    handover_reasons: dict[str, tuple[str, ...]]
    language_markers: dict[TLanguage, tuple[str, ...]]


class JoinEdge(Frozen):
    """A many-to-one edge: each row of ``source`` matches at most one row of ``target``."""

    source: str
    source_column: str
    target: str
    target_column: str
