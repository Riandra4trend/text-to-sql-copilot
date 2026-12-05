"""The HTTP API: answers, the error envelope, personas, history and the read-only views."""

from __future__ import annotations

from api_support import client_for
from copilot_api.request_context import REQUEST_ID_HEADER
from copilot_support import scripted

BANDUNG = {"X-Persona": "manajer-bandung"}
HERO = {"question": "Berapa penjualan bersih per cabang bulan lalu?"}


def test_health_names_the_version_and_the_data_date(client):
    body = client.get("/health").json()
    assert body == {
        "status": "ok",
        "service": "copilot-api",
        "version": "0.1.1",
        "as_of": "2026-10-14",
        "data_through": "2026-10-13",
        "model": "none",
    }


def test_ask_returns_the_full_answer(client):
    response = client.post("/api/ask", json=HERO, headers={REQUEST_ID_HEADER: "client-req-0001"})
    body = response.json()
    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] == "client-req-0001"
    assert body["provenance"] == "planner"
    assert body["row_count"] == 12
    assert body["chart"]["kind"] == "bar"
    assert body["columns"][1] == {
        "name": "net_revenue",
        "label": "Penjualan bersih",
        "kind": "number",
        "format": "idr",
        "role": "measure",
    }
    assert body["lineage"]["measures"][0]["formula"] == "gross_sales - returns_amount"
    assert {"sql", "explanation", "notices", "trace", "retrieval", "terms", "cost"} <= body.keys()


def test_a_persona_header_scopes_the_answer(client):
    body = client.post("/api/ask", json=HERO, headers=BANDUNG).json()
    assert [row[0] for row in body["rows"]] == ["Cabang Bandung"]
    assert body["scope"] == "Cabang Bandung"


def test_a_refusal_is_the_error_envelope_with_rules_and_request_id(client):
    response = client.post("/api/sql/run", json={"sql": "DELETE FROM orders"})
    error = response.json()["error"]
    assert response.status_code == 403
    assert error["code"] == "sql_refused"
    assert error["message"] == "The SQL was refused by the guardrails and was not run."
    assert error["details"]["violations"][0]["rule"] == "not_a_query"
    assert error["request_id"] == response.headers[REQUEST_ID_HEADER]


def test_a_hidden_measure_is_forbidden(client):
    response = client.post("/api/ask", json={"question": "Laba kotor bulan lalu"}, headers=BANDUNG)
    assert (response.status_code, response.json()["error"]["code"]) == (403, "measure_not_allowed")


def test_a_question_beyond_the_planner_explains_why(client):
    response = client.post("/api/ask", json={"question": "Penjualan bersih bulan ini dibandingkan bulan lalu"})
    error = response.json()["error"]
    assert (response.status_code, error["code"], error["details"]["reason"]) == (
        422,
        "question_not_understood",
        "comparison",
    )


def test_validation_errors_name_the_field(client):
    response = client.post("/api/ask", json={"question": "x"})
    error = response.json()["error"]
    assert (response.status_code, error["code"]) == (422, "validation_error")
    assert error["details"][0]["loc"] == ["body", "question"]


def test_an_unknown_persona_is_not_found(client):
    response = client.post("/api/ask", json=HERO, headers={"X-Persona": "direktur-rahasia"})
    assert (response.status_code, response.json()["error"]["code"]) == (404, "persona_not_found")


def test_check_shows_the_rewrite_without_running(client):
    body = client.post(
        "/api/sql/check", json={"sql": "SELECT branch_name FROM branches"}, headers={"X-Persona": "manajer-makassar"}
    ).json()
    assert body["injected"] == ["branch_id IN (11)", "LIMIT 500"]
    assert [n["code"] for n in body["notices"]] == ["row_scope_applied", "limit_added", "cost_checked"]


def test_run_sql_answers_in_the_requested_language(client):
    body = client.post(
        "/api/sql/run", json={"sql": "SELECT COUNT(*) AS order_count FROM orders", "language": "id"}
    ).json()
    assert body["provenance"] == "user"
    assert body["headline"].startswith("Jumlah pesanan: ")


def test_history_keeps_recent_questions_per_persona(client):
    client.post(
        "/api/ask", json={"question": "Jumlah pesanan bulan lalu"}, headers={"X-Persona": "manajer-wilayah-timur"}
    )
    client.post("/api/ask", json={"question": "Laba kotor bulan lalu"}, headers={"X-Persona": "manajer-wilayah-timur"})
    entries = client.get("/api/history", headers={"X-Persona": "manajer-wilayah-timur"}).json()
    assert [(e["question"], e["outcome"]) for e in entries][:2] == [
        ("Laba kotor bulan lalu", "measure_not_allowed"),
        ("Jumlah pesanan bulan lalu", "answered"),
    ]


def test_read_only_views(client):
    assert next(p["id"] for p in client.get("/api/personas").json()) == "analis-pusat"
    assert len(client.get("/api/examples").json()) == 10
    semantic = client.get("/api/semantic").json()
    assert len(semantic["measures"]) == 11
    last_month = next(p for p in semantic["periods"] if p["name"] == "last_month")
    assert (last_month["start"], last_month["end"]) == ("2026-09-01", "2026-09-30")
    erd = client.get("/api/semantic/erd").json()
    assert (len(erd["entities"]), len(erd["relations"])) == (6, 9)
    roles = {role["name"]: role for role in client.get("/api/guardrails").json()["roles"]}
    assert roles["branch_manager"]["hidden_columns"] == ["order_lines.unit_cost"]
    assert client.get("/api/evaluation").json()["summary"]["guardrail_passed"] == 43


def test_a_missing_report_is_a_typed_not_found(api_settings, copilot, tmp_path):
    settings = api_settings.model_copy(update={"report_path": tmp_path / "missing.json"})
    with client_for(settings, copilot) as missing:
        response = missing.get("/api/evaluation")
    assert (response.status_code, response.json()["error"]["code"]) == (404, "report_not_found")


def test_an_unexpected_failure_hides_its_text(api_settings, copilot, monkeypatch):
    with client_for(api_settings, copilot) as failing:
        monkeypatch.setattr(failing.app.state.services.copilot, "ask", _explode)
        response = failing.post("/api/ask", json=HERO)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret" not in response.text


def _explode(*_: object) -> None:
    raise RuntimeError("secret connection string")


def test_the_model_path_through_the_api(api_settings, parts):
    question = "Kategori apa yang paling banyak diretur kecuali Minuman bulan lalu?"
    sql = (
        "```sql\nSELECT p.category, SUM(r.refund_amount) AS returns_amount FROM returns r "
        "JOIN products p ON r.product_id = p.product_id GROUP BY 1\n```"
    )
    copilot, _ = scripted(parts, {question: [sql]})
    with client_for(api_settings, copilot) as model_client:
        body = model_client.post("/api/ask", json={"question": question}).json()
    assert (body["provenance"], body["provenance_label"]) == ("model", "Scripted demo model")


def test_the_built_web_app_is_served_beside_the_api(api_settings, copilot, web_dist):
    settings = api_settings.model_copy(update={"web_dist": web_dist})
    with client_for(settings, copilot) as web:
        assert "Text-to-SQL Copilot" in web.get("/").text
        assert "Text-to-SQL Copilot" in web.get("/model").text
        assert web.get("/assets/app.js").status_code == 200
        missing = web.get("/api/does-not-exist")
    assert (missing.status_code, missing.json()["error"]["code"]) == (404, "not_found")
