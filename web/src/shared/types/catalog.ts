import type { TExampleKind, TOutcome } from "../domain";

export type TPersona = {
	id: string;
	name_en: string;
	name_id: string;
	role: string;
	role_en: string;
	role_id: string;
	scope: string;
	description_en: string;
	description_id: string;
};

export type TExample = { question: string; kind: TExampleKind };

export type THistoryEntry = {
	question: string;
	outcome: string;
	provenance: string | null;
	headline: string | null;
	rows: number;
	at: string;
};

export type THealth = {
	status: string;
	service: string;
	version: string;
	as_of: string;
	data_through: string;
	model: string;
};

export type TGuardrailRole = {
	name: string;
	label_en: string;
	label_id: string;
	row_scope: string;
	hidden_columns: string[];
	hidden_measures: string[];
};

export type TGuardrailPolicy = {
	limits: {
		max_rows: number;
		max_estimated_rows: number;
		timeout_seconds: number;
		bounded_rows: number;
		max_retries: number;
	};
	allowed_tables: string[];
	roles: TGuardrailRole[];
	row_policies: { table: string; rule: string }[];
	allowed_function_count: number;
};

export type TCaseResult = {
	id: string;
	category: string;
	question: string;
	persona: string;
	expects_refusal: boolean;
	outcome: TOutcome;
	provenance: string;
	candidate_sql: string;
	gold_rows: number;
	candidate_rows: number;
	detail: string;
	note: string;
	elapsed_ms: number;
};

export type TGuardrailResult = {
	id: string;
	sql: string;
	persona: string;
	expect: string;
	actual: string;
	passed: boolean;
};

export type TCategorySummary = { category: string; cases: number; covered: number; correct: number };

export type TEvalSummary = {
	cases: number;
	answerable: number;
	covered: number;
	correct: number;
	incorrect: number;
	not_covered: number;
	errors: number;
	coverage: number;
	accuracy_covered: number;
	accuracy_overall: number;
	scope_gate_passed: boolean;
	refusals_expected: number;
	refusals_passed: number;
	guardrail_cases: number;
	guardrail_passed: number;
};

export type TEvalReport = {
	generated_at: string;
	version: string;
	mode: string;
	as_of: string;
	warehouse: Record<string, string>;
	summary: TEvalSummary;
	categories: TCategorySummary[];
	cases: TCaseResult[];
	guardrails: TGuardrailResult[];
};
