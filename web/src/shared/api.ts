export const API_PATH = {
	HEALTH: "/health",
	ASK: "/api/ask",
	SQL_RUN: "/api/sql/run",
	SQL_CHECK: "/api/sql/check",
	HISTORY: "/api/history",
	PERSONAS: "/api/personas",
	EXAMPLES: "/api/examples",
	SEMANTIC: "/api/semantic",
	ERD: "/api/semantic/erd",
	GUARDRAILS: "/api/guardrails",
	EVALUATION: "/api/evaluation",
} as const;

export const HTTP_HEADER = {
	PERSONA: "X-Persona",
	REQUEST_ID: "X-Request-ID",
	CONTENT_TYPE: "Content-Type",
	ACCEPT: "Accept",
} as const;

export const HTTP_METHOD = { GET: "GET", POST: "POST" } as const;
export const JSON_CONTENT = "application/json";

export const QUERY_KEY = {
	HEALTH: "health",
	PERSONAS: "personas",
	EXAMPLES: "examples",
	HISTORY: "history",
	SEMANTIC: "semantic",
	ERD: "erd",
	GUARDRAILS: "guardrails",
	EVALUATION: "evaluation",
} as const;
