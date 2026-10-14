"""Demo personas: job titles with a role and a branch scope, standing in for an identity provider's claims."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from .access import Principal
from .errors import SemanticModelError
from .execution.warehouse import Warehouse
from .semantic.layer import SemanticLayer
from .semantic.model import Label
from .version import REPOSITORY_ROOT

DEFAULT_PERSONAS = REPOSITORY_ROOT / "demo" / "personas.yaml"
DEFAULT_PERSONA = "analis-pusat"
BRANCH_CODES_SQL = "SELECT branch_code, branch_id FROM branches"


class Persona(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: Label
    role: str
    branches: tuple[str, ...] = ()
    scope: str = ""
    description: Label


class PersonaDirectory:
    def __init__(self, personas: list[Persona], branch_ids: dict[str, int], layer: SemanticLayer) -> None:
        roles = {role.name: role for role in layer.access.roles}
        problems = [f"persona {p.id}: unknown role {p.role}" for p in personas if p.role not in roles]
        problems += [
            f"persona {p.id}: scoped role without branches"
            for p in personas
            if p.role in roles and roles[p.role].row_scope == "branches" and not p.branches
        ]
        problems += [
            f"persona {p.id}: unknown branch {code}" for p in personas for code in p.branches if code not in branch_ids
        ]
        if problems:
            raise SemanticModelError(details=problems)
        self._personas = {persona.id: persona for persona in personas}
        self._branch_ids = branch_ids
        self._scoped = {name for name, role in roles.items() if role.row_scope == "branches"}

    def all(self) -> list[Persona]:
        return list(self._personas.values())

    def get(self, persona_id: str) -> Persona | None:
        return self._personas.get(persona_id)

    def principal(self, persona_id: str) -> Principal:
        persona = self._personas[persona_id]
        if persona.role not in self._scoped:
            return Principal(user_id=persona.id, role=persona.role)
        ids = tuple(sorted(self._branch_ids[code] for code in persona.branches))
        return Principal(user_id=persona.id, role=persona.role, branch_ids=ids, scope_label=persona.scope)


def load_personas(warehouse: Warehouse, layer: SemanticLayer, path: Path = DEFAULT_PERSONAS) -> PersonaDirectory:
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    personas = [Persona.model_validate(item) for item in document.get("personas", [])]
    branch_ids = {str(code): int(branch_id) for code, branch_id in warehouse.query(BRANCH_CODES_SQL)}
    return PersonaDirectory(personas, branch_ids, layer)
