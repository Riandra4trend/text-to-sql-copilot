"""The rule-based planner: turn matched phrases into a plan, or hand the question over with a reason.

The planner only answers when every content word was understood. Exclusions, comparisons between periods,
shares of a total and averages over time are named as handover reasons rather than guessed at, and a
dimension that cannot break a measure down (a return reason for gross sales) is refused here, before any SQL.
"""

from __future__ import annotations

from datetime import date

from .. import messages
from ..nlp.normalise import NormalisedQuestion
from ..semantic.layer import SemanticLayer
from .matcher import Match, MatchResult, match_tokens
from .periods import DateRange, ExplicitParser, resolve_relative
from .plan import ASC, DESC, Handover, MatchedTerm, MemberFilter, Plan, TDirection
from .vocabulary import (
    DIMENSION,
    GRAIN,
    HANDOVER,
    MEASURE,
    MEMBER,
    PERIOD,
    RANK_ASC,
    RANK_DESC,
    RANK_MEASURE,
    TREND,
    Vocabulary,
)

COMPARISON = "comparison"


class Planner:
    def __init__(self, layer: SemanticLayer, vocabulary: Vocabulary, as_of: date) -> None:
        self._layer = layer
        self._vocabulary = vocabulary
        self._periods = ExplicitParser(layer.time, as_of)
        self._as_of = as_of

    def match(self, question: NormalisedQuestion) -> MatchResult:
        tokens = list(question.tokens)
        return match_tokens(tokens, self._vocabulary, self._periods.find(tokens))

    def plan(self, question: NormalisedQuestion) -> Plan | Handover:
        result = self.match(question)
        terms = _terms(result)
        handovers = [m for m in result.matches if m.term.kind == HANDOVER]
        if handovers:
            return Handover(reason=handovers[0].term.target, words=tuple(m.text for m in handovers), terms=terms)
        if result.unresolved or len(result.numbers) > 1:
            words = result.unresolved or tuple(str(number) for number in result.numbers)
            return Handover(reason=messages.HANDOVER_UNKNOWN_WORDS, words=words, terms=terms)
        measures = tuple(dict.fromkeys(m.term.target for m in result.matches if m.term.kind in (MEASURE, RANK_MEASURE)))
        if not measures:
            return Handover(reason=messages.HANDOVER_NO_MEASURE, terms=terms)
        periods = self._resolve_periods(result)
        if len(periods) > 1:
            return Handover(reason=COMPARISON, words=tuple(p.label_en for p in periods), terms=terms)
        filters = _filters(result.matches)
        dimensions = _dimensions(result.matches)
        blocked = self._inapplicable(measures, (*dimensions, *(f.dimension for f in filters)))
        if blocked is not None:
            return Handover(reason=messages.HANDOVER_DIMENSION_NOT_APPLICABLE, words=blocked, terms=terms)
        direction, top_n = _ranking(result)
        grain = next((m.term.target for m in result.matches if m.term.kind in (GRAIN, TREND)), None)
        return Plan.model_validate(
            {
                "measures": measures,
                "dimensions": dimensions,
                "grain": grain,
                "period": periods[0] if periods else None,
                "filters": filters,
                "direction": direction,
                "top_n": top_n,
                "language": question.language,
                "terms": terms,
            }
        )

    def _resolve_periods(self, result: MatchResult) -> list[DateRange]:
        explicit = [span.period for span in result.periods]
        relative = []
        for match in result.matches:
            if match.term.kind == PERIOD:
                spec = next(p for p in self._layer.time.periods if p.name == match.term.target)
                relative.append(resolve_relative(spec.name, self._as_of, spec.label.en, spec.label.id))
        return explicit + relative

    def _inapplicable(self, measures: tuple[str, ...], dimensions: tuple[str, ...]) -> tuple[str, str] | None:
        layer = self._layer
        for measure in measures:
            for base in layer.base_measures(measure):
                for name in dimensions:
                    if base.entity and layer.join_path(base.entity, layer.dimension(name).entity) is None:
                        return (layer.dimension(name).label.en, layer.measure(measure).label.en)
        return None


def _terms(result: MatchResult) -> tuple[MatchedTerm, ...]:
    found = [
        MatchedTerm(text=m.text, kind=m.term.kind, target=m.term.target, value=m.term.value) for m in result.matches
    ]
    found += [MatchedTerm(text=p.period.label_en, kind=PERIOD, target=p.period.label_en) for p in result.periods]
    return tuple(found)


def _filters(matches: tuple[Match, ...]) -> tuple[MemberFilter, ...]:
    grouped: dict[str, list[str]] = {}
    for match in matches:
        if match.term.kind == MEMBER:
            values = grouped.setdefault(match.term.target, [])
            if match.term.value not in values:
                values.append(match.term.value)
    return tuple(MemberFilter(dimension=name, values=tuple(values)) for name, values in grouped.items())


def _dimensions(matches: tuple[Match, ...]) -> tuple[str, ...]:
    """A dimension word directly before one of its own members labels a filter ("kategori minuman")."""
    chosen: list[str] = []
    for index, match in enumerate(matches):
        if match.term.kind != DIMENSION:
            continue
        following = matches[index + 1] if index + 1 < len(matches) else None
        labels_filter = (
            following is not None
            and following.term.kind == MEMBER
            and following.term.target == match.term.target
            and following.start == match.end + 1
        )
        if not labels_filter and match.term.target not in chosen:
            chosen.append(match.term.target)
    return tuple(chosen)


def _ranking(result: MatchResult) -> tuple[TDirection | None, int | None]:
    kinds = [m.term.kind for m in result.matches]
    direction: TDirection | None = (
        ASC if RANK_ASC in kinds else DESC if {RANK_DESC, RANK_MEASURE} & set(kinds) else None
    )
    if result.numbers:
        return direction or DESC, result.numbers[0]
    return direction, (1 if direction else None)
