"""Everything a request needs, built once at start-up and kept on ``app.state``."""

from __future__ import annotations

from dataclasses import dataclass

import yaml
from sql_copilot.access import Principal
from sql_copilot.engine import build_copilot
from sql_copilot.personas import DEFAULT_PERSONA, PersonaDirectory, load_personas
from sql_copilot.pipeline import Copilot

from .errors import PersonaNotFoundError
from .history import History
from .schemas import Example
from .settings import ApiSettings


@dataclass
class Services:
    copilot: Copilot
    personas: PersonaDirectory
    examples: list[Example]
    history: History
    settings: ApiSettings

    def principal(self, persona_id: str | None) -> tuple[str, Principal]:
        chosen = persona_id or DEFAULT_PERSONA
        if self.personas.get(chosen) is None:
            raise PersonaNotFoundError(details={"persona": chosen[:64]})
        return chosen, self.personas.principal(chosen)


def load_examples(settings: ApiSettings) -> list[Example]:
    if not settings.examples_path.is_file():
        return []
    document = yaml.safe_load(settings.examples_path.read_text(encoding="utf-8")) or {}
    return [Example.model_validate(item) for item in document.get("examples", [])]


def build_services(settings: ApiSettings, copilot: Copilot | None = None) -> Services:
    chosen = copilot or build_copilot(settings.engine)
    personas = load_personas(chosen.parts.warehouse, chosen.parts.layer, settings.personas_path)
    return Services(
        copilot=chosen,
        personas=personas,
        examples=load_examples(settings),
        history=History(settings.history_size),
        settings=settings,
    )
