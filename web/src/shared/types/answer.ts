import type { TChartKind, TColumnKind, TProvenance, TValueFormat } from "../domain";

export type TCell = string | number | boolean | null;

export type TAnswerColumn = {
	name: string;
	label: string;
	kind: TColumnKind;
	format: TValueFormat | null;
	role: string | null;
};

export type TChartSpec = {
	kind: TChartKind;
	x: string | null;
	y: string[];
	series: string | null;
	reason: string;
};

export type TNotice = { code: string; message: string };

export type TCost = { peak_rows: number; budget: number };

export type TDateRange = { start: string; end: string; label_en: string; label_id: string };

export type TMemberFilter = { dimension: string; values: string[] };

export type TLineageMeasure = {
	name: string;
	label: string;
	definition: string;
	formula: string;
	owner: string;
	contact: string;
};

export type TLineage = {
	measures: TLineageMeasure[];
	dimensions: string[];
	tables: string[];
	columns: string[];
	period: TDateRange | null;
	filters: TMemberFilter[];
};

export type TAttempt = { sql: string; error_code: string | null };

export type TTraceStep = { stage: string; detail: string; ms: number };

export type TRetrievedItem = { kind: string; name: string; label: string; score: number };

export type TMatchedTerm = { text: string; kind: string; target: string; value: string };

export type TAnswer = {
	question: string;
	normalised: string;
	language: "en" | "id";
	provenance: TProvenance;
	provenance_label: string;
	sql: string;
	original_sql: string;
	injected: string[];
	columns: TAnswerColumn[];
	rows: TCell[][];
	row_count: number;
	truncated: boolean;
	chart: TChartSpec;
	headline: string | null;
	explanation: string[];
	lineage: TLineage;
	scope: string;
	notices: TNotice[];
	cost: TCost;
	retrieval: TRetrievedItem[];
	terms: TMatchedTerm[];
	attempts: TAttempt[];
	trace: TTraceStep[];
	cached: boolean;
	as_of: string;
	data_through: string;
	elapsed_ms: number;
};

export type TCheckResult = {
	sql: string;
	original_sql: string;
	notices: TNotice[];
	injected: string[];
	tables: string[];
	columns: string[];
	cost: TCost;
};
