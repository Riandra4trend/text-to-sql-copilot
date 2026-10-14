import { A } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import { ERROR_MESSAGE } from "../messages/errors/message";
import { REFUSAL } from "../test/fixtures";
import { EApiError, toApiError } from "./api-error";
import { errorTitle, humanCode } from "./error-copy";
import { failureHandover, failureModel, failureSliceTables, failureSql, failureViolations } from "./failure";
import { formatCell, formatCompact, formatDate, formatMeasure, formatPercent, formatRupiah } from "./format";
import { formatLine, redact } from "./logger";
import { niceMax, ticks } from "./scales";
import { isInjectedLine, SQL_TOKEN, type TSqlToken, tokenizeSql, toLines } from "./sql-highlight";

const kinds = (sql: string): string[] =>
	A.map(
		A.filter(tokenizeSql(sql), (token: TSqlToken): boolean => token.kind !== SQL_TOKEN.SPACE),
		(token: TSqlToken): string => `${token.kind}:${token.text}`,
	) as string[];

describe("formatting", (): void => {
	it("formats Rupiah in Indonesian and English", (): void => {
		expect(formatRupiah(452267393, "id")).toBe("Rp 452.267.393");
		expect(formatRupiah(452267393, "en")).toBe("Rp 452,267,393");
		expect(formatCompact(3292588890, "idr", "id")).toBe("Rp 3,3 M");
		expect(formatCompact(452267393, "idr", "en")).toBe("Rp 452.3M");
	});

	it("formats percentages, counts and empty cells", (): void => {
		expect(formatPercent(0.0148, "en")).toBe("1.48%");
		expect(formatMeasure(5543, "count", "id")).toBe("5.543");
		expect(formatCell({ value: null, kind: "number", format: "idr", name: "x" }, "en")).toBe("-");
	});

	it("formats dates by grain", (): void => {
		expect(formatDate("2026-09-01", "en", "month")).toBe("Sep 2026");
		expect(formatDate("2026-07-01", "en", "quarter")).toBe("Q3 2026");
		expect(formatDate("2026-09-01", "id")).toBe("1 Sep 2026");
	});
});

describe("SQL highlighting", (): void => {
	it("classifies keywords, functions, strings, numbers and comments", (): void => {
		expect(kinds("SELECT SUM(x) FROM t WHERE s = 'a''b' AND n > 10 -- note")).toEqual([
			"keyword:SELECT",
			"function:SUM",
			"punctuation:(",
			"identifier:x",
			"punctuation:)",
			"keyword:FROM",
			"identifier:t",
			"keyword:WHERE",
			"identifier:s",
			"punctuation:=",
			"string:'a''b'",
			"keyword:AND",
			"identifier:n",
			"punctuation:>",
			"number:10",
			"comment:-- note",
		]);
	});

	it("splits into lines and marks lines the guardrails added", (): void => {
		const lines = toLines(tokenizeSql("SELECT a\nFROM t\nWHERE branch_id IN (3)\nLIMIT 500"));
		expect(A.map(lines, (line): string => line.text)).toEqual([
			"SELECT a",
			"FROM t",
			"WHERE branch_id IN (3)",
			"LIMIT 500",
		]);
		const marked = A.map(lines, (line): boolean => isInjectedLine(line, ["branch_id IN (3)", "LIMIT 500"]));
		expect(marked).toEqual([false, false, true, true]);
	});
});

describe("scales", (): void => {
	it("rounds the axis maximum up to a readable step", (): void => {
		expect(niceMax(452)).toBe(500);
		expect(niceMax(3292588890)).toBe(5000000000);
		expect(ticks(500, 4)).toEqual([0, 125, 250, 375, 500]);
	});
});

describe("API errors", (): void => {
	it("reads the error envelope with its request id", (): void => {
		const error = toApiError(
			403,
			{ error: { code: "sql_refused", message: "m", details: { a: 1 }, request_id: "r1" } },
			null,
		);
		expect([error.code, error.status, error.requestId]).toEqual(["sql_refused", 403, "r1"]);
	});

	it("treats anything else as a bad response", (): void => {
		expect(toApiError(502, "<html>", "h1").code).toBe("bad_response");
	});

	it("extracts the refusal story", (): void => {
		expect(failureSql(REFUSAL)).toBe("SELECT customer_code, credit_limit FROM customers");
		expect(A.map(failureViolations(REFUSAL), (v): string => v.rule)).toEqual(["column_not_allowed"]);
		expect(failureModel(REFUSAL)).toBe("Scripted demo model");
		expect(failureHandover(REFUSAL)).toContain("limit, kredit");
		expect(failureSliceTables(REFUSAL)).toEqual(["customers"]);
		expect(failureSql(new EApiError("network_error", 0, null, null))).toBeNull();
	});

	it("titles every code and falls back for unknown ones", (): void => {
		expect(errorTitle("sql_refused", ERROR_MESSAGE.en)).toBe("Refused by the guardrails");
		expect(errorTitle("something_new", ERROR_MESSAGE.en)).toBe(ERROR_MESSAGE.en.internal_error);
		expect(humanCode("column_not_allowed")).toBe("column not allowed");
	});
});

describe("logger", (): void => {
	it("masks secrets, personal data and the user's own words", (): void => {
		expect(
			redact({ token: "abc", question: "omzet", note: "mail kepala@example.invalid or 081234567890" }),
		).toEqual({
			token: "***",
			question: "***",
			note: "mail *** or ***",
		});
		const line = JSON.parse(formatLine("warn", "api_request_failed", { status: 500 }));
		expect([line.service, line.event, line.status]).toEqual(["copilot-web", "api_request_failed", 500]);
	});
});
