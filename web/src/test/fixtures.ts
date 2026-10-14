import { EApiError } from "../lib/api-error";
import type { TAnswer } from "../shared/types/answer";

export const SCOPED_SQL = [
	"SELECT",
	"  b.branch_name AS branch",
	"FROM (",
	"  SELECT branch_id, branch_name",
	"  FROM branches",
	"  WHERE",
	"    branch_id IN (9, 10, 11, 12)",
	") AS b",
	"LIMIT 500",
].join("\n");

export const ANSWER: TAnswer = {
	question: "Penjualan bersih per cabang tahun ini",
	normalised: "penjualan bersih per cabang tahun ini",
	language: "id",
	provenance: "planner",
	provenance_label: "planner",
	sql: SCOPED_SQL,
	original_sql: "SELECT b.branch_name AS branch FROM branches AS b",
	injected: ["branch_id IN (9, 10, 11, 12)", "LIMIT 500"],
	columns: [
		{ name: "branch", label: "Cabang", kind: "text", format: null, role: "dimension" },
		{ name: "net_revenue", label: "Penjualan bersih", kind: "number", format: "idr", role: "measure" },
	],
	rows: [
		["Cabang Denpasar", 2194871398],
		["Cabang Makassar", 2573005938],
		["Cabang Jayapura", 851301000],
	],
	row_count: 3,
	truncated: false,
	chart: { kind: "bar", x: "branch", y: ["net_revenue"], series: null, reason: "bars" },
	headline: "Cabang Makassar memimpin dengan Rp 2,57 miliar, disusul Cabang Denpasar (Rp 2,19 miliar).",
	explanation: ["Penjualan bersih per cabang untuk tahun ini.", "Cakupan: Wilayah Timur (4 cabang)."],
	lineage: {
		measures: [
			{
				name: "net_revenue",
				label: "Penjualan bersih",
				definition: "penjualan kotor dikurangi retur",
				formula: "gross_sales - returns_amount",
				owner: "Finance",
				contact: "Financial controller",
			},
		],
		dimensions: ["Cabang"],
		tables: ["branches", "order_lines", "orders", "returns"],
		columns: ["branches.branch_name"],
		period: { start: "2026-01-01", end: "2026-10-13", label_en: "this year", label_id: "tahun ini" },
		filters: [],
	},
	scope: "Wilayah Timur (4 cabang)",
	notices: [
		{ code: "row_scope_applied", message: "Rows are limited to Wilayah Timur (4 cabang)." },
		{ code: "limit_added", message: "No LIMIT was given, so the result is capped at 500 rows." },
	],
	cost: { peak_rows: 52468, budget: 5000000 },
	retrieval: [{ kind: "measure", name: "net_revenue", label: "Net revenue", score: 11.5 }],
	terms: [{ text: "penjualan bersih", kind: "measure", target: "net_revenue", value: "" }],
	attempts: [],
	trace: [{ stage: "plan", detail: "compiled", ms: 1.2 }],
	cached: false,
	as_of: "2026-10-14",
	data_through: "2026-10-13",
	elapsed_ms: 48.5,
};

export const REFUSAL = new EApiError("sql_refused", 403, "req-0001", {
	violations: [
		{
			rule: "column_not_allowed",
			message: "This column is not available to your role.",
			subject: "customers.credit_limit",
		},
	],
	sql: "SELECT customer_code, credit_limit FROM customers",
	provenance: "model",
	attempts: [{ sql: "SELECT customer_code, credit_limit FROM customers", error_code: "sql_refused" }],
	handover: {
		reason: "unknown_words",
		reason_text: "Some words are not in the semantic layer: limit, kredit.",
		words: [],
	},
	model: "Scripted demo model",
	slice: { tables: ["customers"], measures: [] },
});
