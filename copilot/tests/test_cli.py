"""The command lines: ask from the terminal, and run the evaluation into a report file."""

from __future__ import annotations

import json

from sql_copilot.cli import main as ask
from sql_copilot.evaluation.cli import main as evaluate

DOCUMENT_START = "{"


def answer_document(output: str) -> dict:
    """The answer is one indented JSON document; any log lines before it are single-line JSON."""
    lines = output.splitlines()
    start = lines.index(DOCUMENT_START)
    return json.loads("\n".join(lines[start:]))


def test_ask_writes_the_answer_as_json(warehouse_path, capsys):
    assert ask(["Berapa penjualan bersih per cabang bulan lalu?", "--warehouse", str(warehouse_path)]) == 0
    document = answer_document(capsys.readouterr().out)
    assert document["row_count"] == 12
    assert document["provenance"] == "planner"
    assert document["headline"].startswith("Cabang Jakarta Barat memimpin")


def test_ask_runs_sql_for_a_persona_and_reports_refusals(warehouse_path, capsys):
    code = ask(["DELETE FROM orders", "--sql", "--persona", "manajer-bandung", "--warehouse", str(warehouse_path)])
    document = answer_document(capsys.readouterr().out)
    assert code == 1
    assert document["error"]["code"] == "sql_refused"


def test_evaluation_cli_writes_a_report(warehouse_path, tmp_path):
    out = tmp_path / "report.json"
    assert evaluate(["--warehouse", str(warehouse_path), "--out", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["mode"] == "planner"
    assert report["summary"]["scope_gate_passed"] is True


def test_model_evaluation_refuses_to_start_without_a_key(warehouse_path, tmp_path, monkeypatch):
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(name, "")
    code = evaluate(["--warehouse", str(warehouse_path), "--out", str(tmp_path / "r.json"), "--llm"])
    assert code == 2
