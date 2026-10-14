"""Question normalisation: case, accents, abbreviations, Indonesian suffixes and language detection.

The same tokeniser runs over the questions and over every synonym in the semantic layer, so a phrase in the
YAML and the words a user types always meet in the same form.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict

from ..semantic.model import EN, ID, LanguageSpec, TLanguage

TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
UNTIL_SHORTHAND = re.compile(r"\bs\s*/\s*d\b")
UNTIL_WORD = " sampai "
MIN_STEM = 3


class NormalisedQuestion(BaseModel):
    model_config = ConfigDict(frozen=True)

    original: str
    tokens: tuple[str, ...]
    language: TLanguage

    @property
    def text(self) -> str:
        return " ".join(self.tokens)


def fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(UNTIL_SHORTHAND.sub(UNTIL_WORD, fold(text)))


def _expand(tokens: Iterable[str], spec: LanguageSpec) -> list[str]:
    expanded: list[str] = []
    for token in tokens:
        expanded.extend(spec.abbreviations.get(token, token).split())
    return expanded


def _strip_suffix(token: str, spec: LanguageSpec, vocabulary: frozenset[str]) -> str:
    if token in vocabulary:
        return token
    for suffix in spec.suffixes:
        stem = token[: -len(suffix)]
        if token.endswith(suffix) and len(stem) >= MIN_STEM and stem in vocabulary:
            return stem
    return token


def detect_language(tokens: Iterable[str], spec: LanguageSpec) -> TLanguage:
    indonesian = set(spec.language_markers[ID]) | set(spec.fillers[ID])
    english = set(spec.language_markers[EN]) | set(spec.fillers[EN])
    shared = indonesian & english
    words = list(tokens)
    id_score = sum(1 for word in words if word in indonesian and word not in shared)
    en_score = sum(1 for word in words if word in english and word not in shared)
    return EN if en_score > id_score else ID


def normalise(question: str, spec: LanguageSpec, vocabulary: frozenset[str]) -> NormalisedQuestion:
    tokens = [_strip_suffix(token, spec, vocabulary) for token in _expand(tokenize(question), spec)]
    return NormalisedQuestion(original=question, tokens=tuple(tokens), language=detect_language(tokens, spec))
