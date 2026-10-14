"""Wire a copilot from settings: semantic layer, warehouse, catalogue check, members, planner and adapters."""

from __future__ import annotations

from .errors import ModelUnavailableError
from .execution.cache import ResultCache
from .execution.executor import Executor
from .execution.warehouse import Warehouse
from .guardrails.guard import Guardrails
from .llm.adapter import LlmAdapter
from .llm.openai_compatible import OpenAiCompatibleLlm
from .llm.scripted import load_script
from .nlp.normalise import normalise
from .nlp.retrieval import Retriever
from .parts import CopilotParts
from .pipeline import Copilot
from .planner.compiler import Compiler
from .planner.planner import Planner
from .planner.vocabulary import Vocabulary, build_vocabulary
from .semantic.catalog import check_layer_against_catalog, read_catalog
from .semantic.layer import SemanticLayer
from .semantic.loader import load_semantic_layer
from .semantic.members import load_member_index
from .settings import EngineSettings


def build_llm(settings: EngineSettings, layer: SemanticLayer, vocabulary: Vocabulary) -> LlmAdapter | None:
    if settings.llm_provider == "scripted" and settings.llm_script.is_file():
        return load_script(settings.llm_script, lambda text: normalise(text, layer.language, vocabulary.words).text)
    if settings.llm_provider == "openai_compatible":
        if not (settings.llm_api_key and settings.llm_base_url and settings.llm_model):
            raise ModelUnavailableError(details={"provider": settings.llm_provider, "reason": "not configured"})
        return OpenAiCompatibleLlm(settings.llm_base_url, settings.llm_model, settings.llm_api_key)
    return None


def build_parts(settings: EngineSettings, llm: LlmAdapter | None = None, use_settings_llm: bool = True) -> CopilotParts:
    layer = load_semantic_layer(settings.semantic_dir)
    warehouse = Warehouse(settings.warehouse_path)
    catalog = read_catalog(warehouse)
    check_layer_against_catalog(layer, catalog)
    members = load_member_index(layer, warehouse)
    vocabulary = build_vocabulary(layer, members)
    as_of = settings.as_of or warehouse.as_of
    limits = layer.access.guardrails
    cache = ResultCache(settings.cache_size)
    return CopilotParts(
        layer=layer,
        warehouse=warehouse,
        catalog=catalog,
        members=members,
        vocabulary=vocabulary,
        planner=Planner(layer, vocabulary, as_of),
        compiler=Compiler(layer),
        retriever=Retriever(layer),
        guardrails=Guardrails(layer, catalog),
        executor=Executor(warehouse, limits.timeout_seconds, limits.max_rows, cache if settings.cache_size else None),
        cache=cache,
        llm=llm if llm is not None or not use_settings_llm else build_llm(settings, layer, vocabulary),
        as_of=as_of,
    )


def build_copilot(settings: EngineSettings, llm: LlmAdapter | None = None, use_settings_llm: bool = True) -> Copilot:
    return Copilot(build_parts(settings, llm, use_settings_llm))
