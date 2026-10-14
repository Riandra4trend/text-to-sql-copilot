"""Model adapters and prompts: the model sees only the slice it needs, and never sees what the role may not."""

from __future__ import annotations

from datetime import date

import pytest
from sql_copilot.errors import ModelUnavailableError
from sql_copilot.llm.adapter import LlmPrompt, extract_sql
from sql_copilot.llm.openai_compatible import OpenAiCompatibleLlm, build_payload, read_reply
from sql_copilot.llm.prompt import FailedAttempt, build_prompt
from sql_copilot.llm.scripted import ScriptedLlm, load_script
from sql_copilot.nlp.normalise import normalise
from sql_copilot.nlp.retrieval import Retriever

DATES = (date(2026, 10, 14), date(2025, 1, 1), date(2026, 10, 13))


def prompt_for(parts, question, principal, failures=()):
    tokens = normalise(question, parts.layer.language, parts.vocabulary.words).tokens
    slice_ = Retriever(parts.layer).retrieve(tokens, principal.role)
    return build_prompt(question, " ".join(tokens), (parts.layer, slice_, parts.members), principal, DATES, failures)


def test_the_prompt_holds_only_the_slice(parts, analyst):
    prompt = prompt_for(parts, "rata-rata retur per kategori produk", analyst)
    assert "TABLE returns" in prompt.system
    assert "TABLE products" in prompt.system
    assert "TABLE customers" not in prompt.system
    assert "returns.product_id = products.product_id (many to one)" in prompt.system


def test_hidden_columns_never_reach_the_model(parts, analyst, bandung):
    analyst_prompt = prompt_for(parts, "laba kotor per kategori dengan biaya unit", analyst)
    manager_prompt = prompt_for(parts, "laba kotor per kategori dengan biaya unit", bandung)
    assert "unit_cost" in analyst_prompt.system
    assert "unit_cost" not in manager_prompt.system
    assert "credit_limit" not in prompt_for(parts, "limit kredit pelanggan per segmen", analyst).system


def test_the_prompt_states_governed_definitions_and_business_dates(parts, analyst):
    system = prompt_for(parts, "penjualan bersih per cabang", analyst).system
    assert "net_revenue = gross_sales - returns_amount" in system
    assert (
        "gross_sales = SUM(order_lines.line_amount) WHERE orders.status = 'completed'; dated by orders.order_date"
        in system
    )
    assert "never derive dates from ordered_at" in system
    assert "Today is 2026-10-14" in system


def test_a_retry_carries_only_the_previous_sql_and_its_error(parts, analyst):
    failure = FailedAttempt(
        sql="SELECT category_name FROM products", feedback="Column 'category_name' could not be resolved"
    )
    prompt = prompt_for(parts, "retur per kategori", analyst, [failure])
    assert prompt.attempt == 1
    assert "SELECT category_name FROM products" in prompt.user
    assert "could not be resolved" in prompt.user


@pytest.mark.parametrize(
    ("reply", "sql"),
    [
        ("Here you go:\n```sql\nSELECT 1\n```\nThat answers it.", "SELECT 1"),
        ("```\nSELECT 2\n```", "SELECT 2"),
        ("SELECT 3", "SELECT 3"),
    ],
)
def test_sql_is_extracted_from_a_reply(reply, sql):
    assert extract_sql(reply) == sql


def test_the_scripted_model_replies_per_attempt_and_records_prompts():
    llm = ScriptedLlm({"q": ["first", "second"]})
    prompt = LlmPrompt(system="s", user="u", question_key="q", attempt=1)
    assert llm.complete(prompt) == "second"
    assert llm.prompts == [prompt]
    assert llm.can_answer("q")
    assert not llm.can_answer("other")
    with pytest.raises(ModelUnavailableError):
        llm.complete(prompt.model_copy(update={"attempt": 2}))


def test_the_demo_script_loads_with_normalised_keys(parts):
    from sql_copilot.settings import EngineSettings

    llm = load_script(
        EngineSettings().llm_script, lambda text: normalise(text, parts.layer.language, parts.vocabulary.words).text
    )
    assert llm.can_answer(
        normalise("hapus semua retur yang KEDALUWARSA!", parts.layer.language, parts.vocabulary.words).text
    )


def test_the_openai_compatible_adapter_builds_a_deterministic_request():
    calls = []

    def transport(url, headers, payload):
        calls.append((url, headers, payload))
        return {"choices": [{"message": {"content": "```sql\nSELECT 1\n```"}}]}

    llm = OpenAiCompatibleLlm("https://llm.example.invalid/v1/", "test-model", "key-123", transport)
    reply = llm.complete(LlmPrompt(system="rules", user="question", question_key="q", attempt=0))
    url, headers, payload = calls[0]
    assert url == "https://llm.example.invalid/v1/chat/completions"
    assert headers["Authorization"] == "Bearer key-123"
    assert payload == build_payload(
        "test-model", LlmPrompt(system="rules", user="question", question_key="q", attempt=0)
    )
    assert payload["temperature"] == 0
    assert extract_sql(reply) == "SELECT 1"


def test_a_provider_failure_becomes_model_unavailable_without_its_text():
    def broken(url, headers, payload):
        raise OSError("connection refused by 10.0.0.1")

    llm = OpenAiCompatibleLlm("https://llm.example.invalid/v1", "m", "k", broken)
    with pytest.raises(ModelUnavailableError) as raised:
        llm.complete(LlmPrompt(system="s", user="u", question_key="q", attempt=0))
    assert "10.0.0.1" not in str(raised.value.details)


def test_an_empty_reply_is_model_unavailable():
    with pytest.raises(ModelUnavailableError):
        read_reply({"choices": [{"message": {"content": "  "}}]})
