"""A deterministic stand-in for a language model: canned replies per question and attempt.

Tests script exact replies, including wrong ones, to exercise the retry loop and the guardrails. The demo
loads ``demo/llm-script.yaml`` so a few questions outside the planner's reach show the model path end to end;
the interface labels those answers as written by a scripted demo model, never as a real model's work.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import yaml

from ..errors import ModelUnavailableError
from .adapter import LlmPrompt

SCRIPTED = "scripted"
DEFAULT_LABEL = "Scripted demo model"


class ScriptedLlm:
    def __init__(self, script: Mapping[str, Sequence[str]], label: str = DEFAULT_LABEL) -> None:
        self._script = {key: tuple(replies) for key, replies in script.items()}
        self._label = label
        self.prompts: list[LlmPrompt] = []

    @property
    def name(self) -> str:
        return SCRIPTED

    @property
    def label(self) -> str:
        return self._label

    def can_answer(self, question_key: str) -> bool:
        return question_key in self._script

    def complete(self, prompt: LlmPrompt) -> str:
        self.prompts.append(prompt)
        replies = self._script.get(prompt.question_key, ())
        if prompt.attempt >= len(replies):
            raise ModelUnavailableError(details={"provider": SCRIPTED})
        return replies[prompt.attempt]


def load_script(path: Path, key: Callable[[str], str]) -> ScriptedLlm:
    """Read a script file; ``key`` normalises each question the same way the pipeline normalises a user's."""
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    script = {key(item["question"]): item["replies"] for item in document.get("questions", [])}
    return ScriptedLlm(script, document.get("label", DEFAULT_LABEL))
