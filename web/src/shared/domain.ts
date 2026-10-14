export const PROVENANCE = { PLANNER: "planner", MODEL: "model", USER: "user" } as const;
export type TProvenance = (typeof PROVENANCE)[keyof typeof PROVENANCE];

export const CHART_KIND = { KPI: "kpi", BAR: "bar", LINE: "line", TABLE: "table" } as const;
export type TChartKind = (typeof CHART_KIND)[keyof typeof CHART_KIND];

export const VALUE_FORMAT = { IDR: "idr", COUNT: "count", UNITS: "units", PERCENT: "percent" } as const;
export type TValueFormat = (typeof VALUE_FORMAT)[keyof typeof VALUE_FORMAT];

export const COLUMN_KIND = {
	NUMBER: "number",
	DATE: "date",
	TIMESTAMP: "timestamp",
	BOOLEAN: "boolean",
	TEXT: "text",
} as const;
export type TColumnKind = (typeof COLUMN_KIND)[keyof typeof COLUMN_KIND];

export const OUTCOME = {
	CORRECT: "correct",
	INCORRECT: "incorrect",
	NOT_COVERED: "not_covered",
	REFUSED_EXPECTED: "refused_expected",
	REFUSED_UNEXPECTED: "refused_unexpected",
	ERROR: "error",
} as const;
export type TOutcome = (typeof OUTCOME)[keyof typeof OUTCOME];

export const ERROR_CODE = {
	QUESTION_NOT_UNDERSTOOD: "question_not_understood",
	MEASURE_NOT_ALLOWED: "measure_not_allowed",
	SQL_REFUSED: "sql_refused",
	SQL_SYNTAX_ERROR: "sql_syntax_error",
	UNKNOWN_REFERENCE: "unknown_reference",
	QUERY_TOO_EXPENSIVE: "query_too_expensive",
	QUERY_TIMEOUT: "query_timeout",
	QUERY_FAILED: "query_failed",
	ATTEMPTS_EXHAUSTED: "attempts_exhausted",
	MODEL_UNAVAILABLE: "model_unavailable",
	VALIDATION_ERROR: "validation_error",
	PERSONA_NOT_FOUND: "persona_not_found",
	REPORT_NOT_FOUND: "report_not_found",
	NOT_FOUND: "not_found",
	SERVICE_UNAVAILABLE: "service_unavailable",
	INTERNAL_ERROR: "internal_error",
	NETWORK_ERROR: "network_error",
	BAD_RESPONSE: "bad_response",
} as const;
export type TErrorCode = (typeof ERROR_CODE)[keyof typeof ERROR_CODE];

export const EXAMPLE_KIND = { PLANNER: "planner", MODEL: "model", REFUSAL: "refusal" } as const;
export type TExampleKind = (typeof EXAMPLE_KIND)[keyof typeof EXAMPLE_KIND];

export const ENTITY_KIND = { FACT: "fact", DIMENSION: "dimension" } as const;

export const ANSWERED = "answered";
export const GRAIN_ROLE = "grain";
export const DIMENSION_ROLE = "dimension";
export const MEASURE_ROLE = "measure";
export const NO_MODEL = "none";

export const NOTICE_CODE = {
	LIMIT_ADDED: "limit_added",
	LIMIT_LOWERED: "limit_lowered",
	ROW_SCOPE: "row_scope_applied",
	STAR_EXPANDED: "star_expanded",
	COST_CHECKED: "cost_checked",
} as const;
