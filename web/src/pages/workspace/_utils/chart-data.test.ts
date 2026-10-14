import { A } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import type { TBar } from "../../../components/charts/bar-chart";
import type { TAnswer } from "../../../shared/types/answer";
import { ANSWER } from "../../../test/fixtures";
import { barData, kpiFigures, lineData } from "./chart-data";

const TREND: TAnswer = {
	...ANSWER,
	columns: [
		{ name: "month", label: "Month", kind: "date", format: null, role: "grain" },
		{ name: "branch", label: "Branch", kind: "text", format: null, role: "dimension" },
		{ name: "net_revenue", label: "Net revenue", kind: "number", format: "idr", role: "measure" },
	],
	rows: [
		["2026-02-01", "A", 20],
		["2026-01-01", "A", 10],
		["2026-01-01", "B", 5],
	],
	chart: { kind: "line", x: "month", y: ["net_revenue"], series: "branch", reason: "" },
};

describe("chart data", (): void => {
	it("sorts bars by value, largest first", (): void => {
		const data = barData(ANSWER);
		expect(A.map(data?.bars ?? [], (bar: TBar): string => bar.label)).toEqual([
			"Cabang Makassar",
			"Cabang Denpasar",
			"Cabang Jayapura",
		]);
		expect(data?.column.format).toBe("idr");
	});

	it("builds one series per category over sorted buckets, leaving gaps empty", (): void => {
		const data = lineData(TREND, "en");
		expect(data?.labels).toEqual(["Jan 2026", "Feb 2026"]);
		expect(data?.series).toEqual([
			{ name: "A", values: [10, 20] },
			{ name: "B", values: [5, null] },
		]);
	});

	it("reads KPI figures from the first row", (): void => {
		const kpi: TAnswer = {
			...ANSWER,
			columns: [
				{ name: "net_revenue", label: "Net revenue", kind: "number", format: "idr", role: "measure" },
			],
			rows: [[3292588890]],
			chart: { kind: "kpi", x: null, y: ["net_revenue"], series: null, reason: "" },
		};
		expect(A.map(kpiFigures(kpi), (figure): number | null => figure.value)).toEqual([3292588890]);
	});
});
