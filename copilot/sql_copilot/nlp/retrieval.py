"""Retrieve the slice of the semantic layer a question needs, ranked by BM25.

Each measure, dimension and entity is one short document: its name, labels and synonyms in both languages.
Definitions are left out on purpose, because they name other measures ("gross sales minus returns") and would
pull them into the ranking. Documents and queries carry bigrams as well as words, so "penjualan bersih"
outranks "penjualan kotor" for a question that says it. Measures the planner already recognised come first,
and other measures stay only within half of the best score. The slice is closed over join paths, so a model
that sees it also sees every table needed to connect a measure to its dimensions, and nothing else.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..semantic.layer import SemanticLayer
from .bm25 import Bm25Index
from .normalise import tokenize

TKind = Literal["measure", "dimension", "entity"]
MEASURE: TKind = "measure"
DIMENSION: TKind = "dimension"
ENTITY: TKind = "entity"
TOP_MEASURES = 3
TOP_DIMENSIONS = 3
TOP_ENTITIES = 2
MIN_SCORE = 0.5
RELATIVE_CUTOFF = 0.5


class RetrievedItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: TKind
    name: str
    label: str
    score: float


class SchemaSlice(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: tuple[RetrievedItem, ...]
    measures: tuple[str, ...]
    dimensions: tuple[str, ...]
    entities: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return not self.entities


def with_bigrams(tokens: Sequence[str]) -> list[str]:
    return [*tokens, *(f"{first}_{second}" for first, second in pairwise(tokens))]


def _text_tokens(*parts: str) -> list[str]:
    tokens: list[str] = []
    for part in parts:
        words = tokenize(part.replace("_", " "))
        tokens.extend(with_bigrams(words))
    return tokens


class Retriever:
    def __init__(self, layer: SemanticLayer) -> None:
        self._layer = layer
        self._documents: list[tuple[TKind, str, str]] = []
        corpus: list[list[str]] = []
        for measure in layer.measures:
            self._documents.append((MEASURE, measure.name, measure.label.en))
            corpus.append(_text_tokens(measure.name, measure.label.en, measure.label.id, *measure.synonyms))
        for dimension in layer.dimensions:
            self._documents.append((DIMENSION, dimension.name, dimension.label.en))
            corpus.append(_text_tokens(dimension.name, dimension.label.en, dimension.label.id, *dimension.synonyms))
        for entity in layer.entities:
            self._documents.append((ENTITY, entity.name, entity.label.en))
            corpus.append(
                _text_tokens(entity.name, entity.label.en, entity.label.id, entity.description, *entity.synonyms)
            )
        self._index = Bm25Index(corpus)
        self._fillers = frozenset(word for words in layer.language.fillers.values() for word in words)

    def rank(self, tokens: Sequence[str]) -> list[RetrievedItem]:
        """Filler words ("per", "yang", "the") are dropped first, so they cannot match a description."""
        content = [token for token in tokens if token not in self._fillers]
        scores = self._index.scores(with_bigrams(content))
        ranked = [
            RetrievedItem(kind=kind, name=name, label=label, score=round(score, 3))
            for (kind, name, label), score in zip(self._documents, scores, strict=True)
            if score >= MIN_SCORE
        ]
        return sorted(ranked, key=lambda item: -item.score)

    def retrieve(
        self, tokens: Sequence[str], role: str, extra_dimensions: Sequence[str] = (), extra_measures: Sequence[str] = ()
    ) -> SchemaSlice:
        layer = self._layer
        ranked = [
            item
            for item in self.rank(tokens)
            if item.kind != MEASURE or layer.measure_visible(layer.measure(item.name), role)
        ]
        scored = [item for item in ranked if item.kind == MEASURE]
        floor = scored[0].score * RELATIVE_CUTOFF if scored else 0.0
        recognised = [name for name in extra_measures if layer.measure_visible(layer.measure(name), role)]
        measures = list(dict.fromkeys([*recognised, *(item.name for item in scored if item.score >= floor)]))
        measures = measures[: max(TOP_MEASURES, len(recognised))]
        dimensions = [item.name for item in ranked if item.kind == DIMENSION][:TOP_DIMENSIONS]
        dimensions += [name for name in extra_dimensions if name not in dimensions]
        named = [item.name for item in ranked if item.kind == ENTITY][:TOP_ENTITIES]
        facts = [base.entity for name in measures for base in layer.base_measures(name) if base.entity]
        required = [entity for name in measures for entity in layer.measure_entities(name)]
        dimension_entities = [layer.dimension(name).entity for name in dimensions]
        entities = list(dict.fromkeys([*facts, *required, *named, *dimension_entities]))
        for fact in facts:
            for target in list(entities):
                for edge in layer.join_path(fact, target) or ():
                    if edge.target not in entities:
                        entities.append(edge.target)
        kept = [item for item in ranked if item.name in {*measures, *dimensions, *entities}]
        return SchemaSlice(
            items=tuple(kept), measures=tuple(measures), dimensions=tuple(dimensions), entities=tuple(entities)
        )
