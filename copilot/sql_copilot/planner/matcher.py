"""Phrase matching of question tokens against the vocabulary, by the reading that leaves the fewest words unexplained.

Explicit periods are found first and their tokens set aside. The rest is segmented by dynamic programming: each
token is either the start of a phrase in the vocabulary or a single word, and the chosen segmentation minimises
unresolved words first and the number of segments second. Greedy longest-first matching reads "jumlah unit
diretur" as "jumlah unit" (units sold) plus a stray "diretur"; this reads it as a filler plus "unit diretur"
(returned units), which explains every word. A word left unresolved still stops the planner.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .periods import PeriodSpan
from .vocabulary import FILLER, Term, Vocabulary

MAX_TOP_N = 100
TCost = tuple[int, int]


class Match(BaseModel):
    model_config = ConfigDict(frozen=True)

    term: Term
    start: int
    end: int
    text: str


class MatchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    matches: tuple[Match, ...]
    periods: tuple[PeriodSpan, ...]
    numbers: tuple[int, ...]
    unresolved: tuple[str, ...]


def _number(token: str, vocabulary: Vocabulary) -> int | None:
    if token.isdigit():
        value = int(token)
        return value if 1 <= value <= MAX_TOP_N else None
    return vocabulary.number_words.get(token)


def _word_cost(tokens: list[str], index: int, vocabulary: Vocabulary) -> int:
    """A lone word costs nothing when it is a number or a count suffix after one ("5 besar"), else one."""
    if _number(tokens[index], vocabulary) is not None:
        return 0
    after_number = index > 0 and _number(tokens[index - 1], vocabulary) is not None
    return 0 if after_number and tokens[index] in vocabulary.count_suffixes else 1


def _segment(tokens: list[str], vocabulary: Vocabulary, consumed: set[int]) -> list[tuple[int, int, Term | None]]:
    size = len(tokens)
    longest = vocabulary.max_length
    best: list[TCost] = [(0, 0)] * (size + 1)
    choice: list[tuple[int, Term | None]] = [(1, None)] * (size + 1)
    for index in range(size - 1, -1, -1):
        if index in consumed:
            best[index], choice[index] = best[index + 1], (1, None)
            continue
        unresolved, segments = best[index + 1]
        options: list[tuple[TCost, int, Term | None]] = [
            ((unresolved + _word_cost(tokens, index, vocabulary), segments + 1), 1, None)
        ]
        for length in range(1, min(longest, size - index) + 1):
            if index + length - 1 in consumed:
                break
            term = vocabulary.phrases.get(tuple(tokens[index : index + length]))
            if term is not None:
                rest_unresolved, rest_segments = best[index + length]
                options.append(((rest_unresolved, rest_segments + 1), length, term))
        cost, length, term = min(options, key=lambda option: (option[0], -option[1]))
        best[index], choice[index] = cost, (length, term)
    plan: list[tuple[int, int, Term | None]] = []
    index = 0
    while index < size:
        length, term = choice[index]
        if index not in consumed:
            plan.append((index, length, term))
        index += length
    return plan


def match_tokens(tokens: list[str], vocabulary: Vocabulary, periods: list[PeriodSpan]) -> MatchResult:
    consumed = {position for span in periods for position in range(span.start_index, span.end_index + 1)}
    matches: list[Match] = []
    numbers: list[int] = []
    unresolved: list[str] = []
    for start, length, term in _segment(tokens, vocabulary, consumed):
        if term is not None:
            if term.kind != FILLER:
                text = " ".join(tokens[start : start + length])
                matches.append(Match(term=term, start=start, end=start + length - 1, text=text))
            continue
        number = _number(tokens[start], vocabulary)
        if number is not None:
            numbers.append(number)
        elif _word_cost(tokens, start, vocabulary):
            unresolved.append(tokens[start])
    return MatchResult(
        matches=tuple(matches), periods=tuple(periods), numbers=tuple(numbers), unresolved=tuple(unresolved)
    )
