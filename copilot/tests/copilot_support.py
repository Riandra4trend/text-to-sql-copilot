"""Helpers shared by tests: question keys as the pipeline computes them, and copilots with a scripted model."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence

from sql_copilot.llm.scripted import ScriptedLlm
from sql_copilot.nlp.normalise import normalise
from sql_copilot.parts import CopilotParts
from sql_copilot.pipeline import Copilot


def question_key(parts: CopilotParts, question: str) -> str:
    return normalise(question, parts.layer.language, parts.vocabulary.words).text


def scripted(parts: CopilotParts, script: Mapping[str, Sequence[str]]) -> tuple[Copilot, ScriptedLlm]:
    """A copilot whose model replies are scripted per question, keyed exactly as the pipeline keys them."""
    llm = ScriptedLlm({question_key(parts, question): replies for question, replies in script.items()})
    return Copilot(dataclasses.replace(parts, llm=llm)), llm
