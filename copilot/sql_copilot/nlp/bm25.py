"""Okapi BM25 over short documents, in plain Python.

The semantic layer has a few dozen documents, so an exact in-memory index is instant and keeps the ranking
inspectable: every score in the answer's retrieval trace can be recomputed by hand from this file.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence

K1 = 1.5
B = 0.75


class Bm25Index:
    def __init__(self, documents: Sequence[Sequence[str]], k1: float = K1, b: float = B) -> None:
        self._k1 = k1
        self._b = b
        self._frequencies = [Counter(document) for document in documents]
        self._lengths = [len(document) for document in documents]
        self._average = (sum(self._lengths) / len(self._lengths)) if self._lengths else 0.0
        document_frequency: Counter[str] = Counter()
        for frequencies in self._frequencies:
            document_frequency.update(frequencies.keys())
        total = len(documents)
        self._idf = {
            term: math.log(1.0 + (total - count + 0.5) / (count + 0.5)) for term, count in document_frequency.items()
        }

    def idf(self, term: str) -> float:
        return self._idf.get(term, 0.0)

    def score(self, query: Sequence[str], index: int) -> float:
        frequencies = self._frequencies[index]
        length_norm = 1.0 - self._b + self._b * (self._lengths[index] / self._average if self._average else 0.0)
        total = 0.0
        for term in query:
            frequency = frequencies.get(term, 0)
            if frequency:
                total += self.idf(term) * frequency * (self._k1 + 1.0) / (frequency + self._k1 * length_norm)
        return total

    def scores(self, query: Sequence[str]) -> list[float]:
        return [self.score(query, index) for index in range(len(self._frequencies))]
