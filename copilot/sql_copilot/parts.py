"""The assembled components of one copilot. ``engine.build_parts`` wires them from settings."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .execution.cache import ResultCache
from .execution.executor import Executor
from .execution.warehouse import Warehouse
from .guardrails.guard import Guardrails
from .llm.adapter import LlmAdapter
from .nlp.retrieval import Retriever
from .planner.compiler import Compiler
from .planner.planner import Planner
from .planner.vocabulary import Vocabulary
from .semantic.catalog import Catalog
from .semantic.layer import SemanticLayer
from .semantic.members import MemberIndex


@dataclass(frozen=True)
class CopilotParts:
    layer: SemanticLayer
    warehouse: Warehouse
    catalog: Catalog
    members: MemberIndex
    vocabulary: Vocabulary
    planner: Planner
    compiler: Compiler
    retriever: Retriever
    guardrails: Guardrails
    executor: Executor
    cache: ResultCache
    llm: LlmAdapter | None
    as_of: date
