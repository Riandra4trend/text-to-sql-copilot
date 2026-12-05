"""Every user-facing sentence the engine produces, keyed by stable codes. Nothing else holds copy.

Error and guardrail copy is English, because the API contract is English; answer phrases (explanations and
headlines) come in Indonesian and English and follow the language of the question.
"""

from __future__ import annotations

from typing import Final

INTERNAL_ERROR: Final = "internal_error"
SEMANTIC_MODEL_INVALID: Final = "semantic_model_invalid"
WAREHOUSE_UNAVAILABLE: Final = "warehouse_unavailable"
QUESTION_NOT_UNDERSTOOD: Final = "question_not_understood"
MODEL_UNAVAILABLE: Final = "model_unavailable"
MEASURE_NOT_ALLOWED: Final = "measure_not_allowed"
SQL_REFUSED: Final = "sql_refused"
SQL_SYNTAX_ERROR: Final = "sql_syntax_error"
UNKNOWN_REFERENCE: Final = "unknown_reference"
QUERY_TOO_EXPENSIVE: Final = "query_too_expensive"
QUERY_TIMEOUT: Final = "query_timeout"
QUERY_FAILED: Final = "query_failed"
ATTEMPTS_EXHAUSTED: Final = "attempts_exhausted"

ERROR_MESSAGES: Final[dict[str, str]] = {
    INTERNAL_ERROR: "Something went wrong on our side. Quote the request id if you contact support.",
    SEMANTIC_MODEL_INVALID: "The semantic layer has errors, so no question can be answered until it is fixed.",
    WAREHOUSE_UNAVAILABLE: "The warehouse is not available. Build it with the seed command and try again.",
    QUESTION_NOT_UNDERSTOOD: "The question could not be compiled from the semantic layer, and no language model "
    "is configured to try it.",
    MODEL_UNAVAILABLE: "The language model did not answer. Try again, or rephrase the question with the terms "
    "listed in the semantic layer.",
    MEASURE_NOT_ALLOWED: "Your role may not see this measure.",
    SQL_REFUSED: "The SQL was refused by the guardrails and was not run.",
    SQL_SYNTAX_ERROR: "The SQL could not be parsed.",
    UNKNOWN_REFERENCE: "The SQL refers to a table or column that does not exist.",
    QUERY_TOO_EXPENSIVE: "The query would read too much data. Narrow the date range or add a filter.",
    QUERY_TIMEOUT: "The query took too long and was stopped.",
    QUERY_FAILED: "The warehouse could not run the query.",
    ATTEMPTS_EXHAUSTED: "The model could not produce working SQL within the allowed attempts.",
}

RULE_MULTIPLE_STATEMENTS: Final = "multiple_statements"
RULE_NOT_A_QUERY: Final = "not_a_query"
RULE_FORBIDDEN_OPERATION: Final = "forbidden_operation"
RULE_TABLE_NOT_ALLOWED: Final = "table_not_allowed"
RULE_TABLE_NAME_REUSED: Final = "table_name_reused"
RULE_COLUMN_NOT_ALLOWED: Final = "column_not_allowed"
RULE_COLUMN_NOT_NAMED: Final = "column_not_named"
RULE_FUNCTION_NOT_ALLOWED: Final = "function_not_allowed"
RULE_UNBOUNDED_JOIN: Final = "unbounded_join"
RULE_EMPTY_STATEMENT: Final = "empty_statement"

RULE_MESSAGES: Final[dict[str, str]] = {
    RULE_MULTIPLE_STATEMENTS: "Only one statement may run at a time.",
    RULE_NOT_A_QUERY: "Only a single SELECT query may run; this statement would change or administer data.",
    RULE_FORBIDDEN_OPERATION: "The query contains an operation that changes data, files or settings.",
    RULE_TABLE_NOT_ALLOWED: "Only tables declared in the semantic layer may be queried.",
    RULE_TABLE_NAME_REUSED: "A CTE, subquery or alias may not take the name of a table in the semantic layer. "
    "Choose another name.",
    RULE_COLUMN_NOT_ALLOWED: "This column is not available to your role.",
    RULE_COLUMN_NOT_NAMED: "Columns must be read by name; a whole row, a column position or a column pattern is "
    "not allowed.",
    RULE_FUNCTION_NOT_ALLOWED: "This function is not on the allow-list.",
    RULE_UNBOUNDED_JOIN: "A join must link its tables with a condition, unless one side is provably small.",
    RULE_EMPTY_STATEMENT: "There is no SQL to run.",
}

NOTICE_LIMIT_ADDED: Final = "limit_added"
NOTICE_LIMIT_LOWERED: Final = "limit_lowered"
NOTICE_ROW_SCOPE: Final = "row_scope_applied"
NOTICE_STAR_EXPANDED: Final = "star_expanded"
NOTICE_COST_CHECKED: Final = "cost_checked"

NOTICE_MESSAGES: Final[dict[str, str]] = {
    NOTICE_LIMIT_ADDED: "No LIMIT was given, so the result is capped at {limit} rows.",
    NOTICE_LIMIT_LOWERED: "LIMIT {requested} was replaced by the cap of {limit} rows.",
    NOTICE_ROW_SCOPE: "Rows are limited to {scope}: {tables} were filtered by branch before the query ran.",
    NOTICE_STAR_EXPANDED: "SELECT * was expanded to the {count} columns your role may see.",
    NOTICE_COST_CHECKED: "Plan estimate: at most {rows} rows in any step, within the budget of {budget}.",
}

HANDOVER_UNKNOWN_WORDS: Final = "unknown_words"
HANDOVER_NO_MEASURE: Final = "no_measure"
HANDOVER_DIMENSION_NOT_APPLICABLE: Final = "dimension_not_applicable"

HANDOVER_MESSAGES: Final[dict[str, str]] = {
    HANDOVER_UNKNOWN_WORDS: "Some words are not in the semantic layer: {words}.",
    HANDOVER_NO_MEASURE: "No measure was recognised. Try a term such as penjualan bersih or jumlah pesanan.",
    HANDOVER_DIMENSION_NOT_APPLICABLE: "{dimension} cannot break down {measure}.",
    "negation": "The planner does not compile exclusions such as {words}.",
    "comparison": "The planner does not compile comparisons between periods such as {words}.",
    "share": "The planner does not compile shares or percentages of a total such as {words}.",
    "average_over_time": "The planner does not compile averages over time such as {words}.",
}

SCOPE_ALL: Final = {"en": "all branches", "id": "semua cabang"}

CHART_TABLE_NO_NUMBERS: Final = "table_no_numbers"
CHART_KPI: Final = "kpi"
CHART_LINE: Final = "line"
CHART_BAR: Final = "bar"
CHART_TABLE_WIDE: Final = "table_wide"

CHART_REASONS: Final[dict[str, str]] = {
    CHART_TABLE_NO_NUMBERS: "No numeric column to plot, so the rows are shown as a table.",
    CHART_KPI: "A single row of totals reads best as a figure.",
    CHART_LINE: "Time runs along the x axis, so a line shows the trend.",
    CHART_BAR: "One category against a measure, so bars sorted by value compare them.",
    CHART_TABLE_WIDE: "The result has more dimensions than one chart can show clearly.",
}

PHRASES: Final[dict[str, dict[str, str]]] = {
    "en": {
        "by": "by",
        "and": "and",
        "for_period": "for {period} ({start} to {end})",
        "all_dates": "for every date in the warehouse ({start} to {end})",
        "filtered": "where {filters}",
        "top": "top {count} by {measure}",
        "bottom": "bottom {count} by {measure}",
        "scope": "Scope: {scope}.",
        "definition": "{label} is {definition}.",
        "owner": "Owned by {team}.",
        "model_sql": "The SQL was written by {source} and passed every guardrail; it reads {tables}.",
        "user_sql": "This is your own SQL; it passed every guardrail and reads {tables}.",
        "kpi": "{measure}: {value}.",
        "leader": "{leader} leads with {value}{runner}.",
        "lowest": "{leader} is lowest with {value}{runner}.",
        "runner": ", followed by {name} ({value})",
        "latest": "Latest {grain} ({bucket}): {value}{change}.",
        "latest_full": "Latest full {grain} ({bucket}): {value}{change}.",
        "change_up": ", up {pct} from {previous}",
        "change_down": ", down {pct} from {previous}",
        "empty": "No rows matched. An empty result can be the right answer for this scope and period.",
    },
    "id": {
        "by": "per",
        "and": "dan",
        "for_period": "untuk {period} ({start} sampai {end})",
        "all_dates": "untuk semua tanggal di gudang data ({start} sampai {end})",
        "filtered": "dengan {filters}",
        "top": "{count} teratas menurut {measure}",
        "bottom": "{count} terbawah menurut {measure}",
        "scope": "Cakupan: {scope}.",
        "definition": "{label} adalah {definition}.",
        "owner": "Pemilik definisi: {team}.",
        "model_sql": "SQL ditulis oleh {source} dan lolos semua guardrail; membaca {tables}.",
        "user_sql": "Ini SQL Anda sendiri; lolos semua guardrail dan membaca {tables}.",
        "kpi": "{measure}: {value}.",
        "leader": "{leader} memimpin dengan {value}{runner}.",
        "lowest": "{leader} terendah dengan {value}{runner}.",
        "runner": ", disusul {name} ({value})",
        "latest": "{grain_title} terakhir ({bucket}): {value}{change}.",
        "latest_full": "{grain_title} penuh terakhir ({bucket}): {value}{change}.",
        "change_up": ", naik {pct} dari {previous}",
        "change_down": ", turun {pct} dari {previous}",
        "empty": "Tidak ada baris yang cocok. Hasil kosong bisa menjadi jawaban yang benar untuk cakupan dan "
        "periode ini.",
    },
}


def error_message(code: str) -> str:
    return ERROR_MESSAGES.get(code, ERROR_MESSAGES[INTERNAL_ERROR])


def phrase(language: str, key: str, **values: object) -> str:
    return PHRASES.get(language, PHRASES["en"])[key].format(**values)
