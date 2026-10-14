"""The phrase dictionary the planner matches questions against, built from the semantic layer and members.

When a phrase belongs to two categories the earlier category wins: measures, then members, dimensions,
grains, periods, ranking words, trend words, handover words and fillers. Every phrase is tokenised by the
same function as the questions, so "Rata-rata nilai pesanan" in the YAML and "rata2 nilai pesanan" typed by a
user meet as the same tokens.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..nlp.normalise import tokenize
from ..semantic.layer import SemanticLayer
from ..semantic.members import MemberIndex

TTermKind = Literal[
    "measure",
    "member",
    "dimension",
    "grain",
    "period",
    "rank_desc",
    "rank_asc",
    "rank_measure",
    "trend",
    "handover",
    "filler",
]
MEASURE: TTermKind = "measure"
MEMBER: TTermKind = "member"
DIMENSION: TTermKind = "dimension"
GRAIN: TTermKind = "grain"
PERIOD: TTermKind = "period"
RANK_DESC: TTermKind = "rank_desc"
RANK_ASC: TTermKind = "rank_asc"
RANK_MEASURE: TTermKind = "rank_measure"
TREND: TTermKind = "trend"
HANDOVER: TTermKind = "handover"
FILLER: TTermKind = "filler"


class Term(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: TTermKind
    target: str
    value: str = ""


class Vocabulary(BaseModel):
    model_config = ConfigDict(frozen=True)

    phrases: dict[tuple[str, ...], Term]
    count_suffixes: frozenset[str]
    number_words: dict[str, int]

    @property
    def max_length(self) -> int:
        return max((len(phrase) for phrase in self.phrases), default=1)

    @property
    def words(self) -> frozenset[str]:
        return frozenset(word for phrase in self.phrases for word in phrase)


def build_vocabulary(layer: SemanticLayer, members: MemberIndex) -> Vocabulary:
    phrases: dict[tuple[str, ...], Term] = {}

    def add(text: str, term: Term) -> None:
        tokens = tuple(tokenize(text))
        if tokens:
            phrases.setdefault(tokens, term)

    for measure in layer.measures:
        for synonym in (measure.name.replace("_", " "), measure.label.en, measure.label.id, *measure.synonyms):
            add(synonym, Term(kind=MEASURE, target=measure.name))
    for tokens, member in members.phrases.items():
        phrases.setdefault(tokens, Term(kind=MEMBER, target=member.dimension, value=member.value))
    for dimension in layer.dimensions:
        for synonym in (dimension.label.en, dimension.label.id, *dimension.synonyms):
            add(synonym, Term(kind=DIMENSION, target=dimension.name))
    for grain in layer.time.grains:
        for synonym in grain.synonyms:
            add(synonym, Term(kind=GRAIN, target=grain.name))
    for period in layer.time.periods:
        for synonym in period.synonyms:
            add(synonym, Term(kind=PERIOD, target=period.name))
    ranking = layer.language.ranking
    for word, measure_name in ranking.implied_measures.items():
        add(word, Term(kind=RANK_MEASURE, target=measure_name))
    for word in ranking.desc:
        add(word, Term(kind=RANK_DESC, target="desc"))
    for word in ranking.asc:
        add(word, Term(kind=RANK_ASC, target="asc"))
    for word in layer.time.trend_words:
        add(word, Term(kind=TREND, target=layer.time.default_trend_grain))
    for reason, words in layer.language.handover_reasons.items():
        for word in words:
            add(word, Term(kind=HANDOVER, target=reason))
    for word in (*(w for words in layer.language.fillers.values() for w in words), *layer.language.qualifiers):
        add(word, Term(kind=FILLER, target=FILLER))
    return Vocabulary(
        phrases=phrases,
        count_suffixes=frozenset(ranking.count_suffixes),
        number_words=dict(layer.language.number_words),
    )
