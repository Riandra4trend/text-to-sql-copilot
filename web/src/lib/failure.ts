import { A } from "@mobily/ts-belt";
import type { TAttempt } from "../shared/types/answer";
import { detailsRecord, type EApiError } from "./api-error";

export type TViolation = { rule: string; message: string; subject: string };

const SQL_KEY = "sql";
const VIOLATIONS_KEY = "violations";
const ATTEMPTS_KEY = "attempts";
const PROVENANCE_KEY = "provenance";
const HANDOVER_KEY = "handover";
const MODEL_KEY = "model";
const SLICE_KEY = "slice";
const TABLES_KEY = "tables";
const SUGGESTIONS_KEY = "suggestions";
const REASON_TEXT_KEY = "reason_text";
const MEASURES_KEY = "measures";
const PEAK_KEY = "peak_rows";
const BUDGET_KEY = "budget";
const LINE_KEY = "line";
const COLUMN_KEY = "column";
const STRING_TYPE = "string";

const text = (value: unknown): string | null => (typeof value === STRING_TYPE ? (value as string) : null);
const list = <T>(value: unknown): T[] => (Array.isArray(value) ? (value as T[]) : []);
const count = (value: unknown): number | null => (typeof value === "number" ? value : null);

export const failureSql = (error: EApiError): string | null => text(detailsRecord(error)[SQL_KEY]);

export const failureViolations = (error: EApiError): TViolation[] =>
	list<TViolation>(detailsRecord(error)[VIOLATIONS_KEY]);

export const failureAttempts = (error: EApiError): TAttempt[] =>
	list<TAttempt>(detailsRecord(error)[ATTEMPTS_KEY]);

export const failureProvenance = (error: EApiError): string | null =>
	text(detailsRecord(error)[PROVENANCE_KEY]);

export const failureSuggestions = (error: EApiError): string[] =>
	list<string>(detailsRecord(error)[SUGGESTIONS_KEY]);

export const failureReason = (error: EApiError): string | null => text(detailsRecord(error)[REASON_TEXT_KEY]);

export const failureMeasures = (error: EApiError): string[] =>
	list<string>(detailsRecord(error)[MEASURES_KEY]);

export const failureCost = (error: EApiError): { peak: number | null; budget: number | null } => ({
	peak: count(detailsRecord(error)[PEAK_KEY]),
	budget: count(detailsRecord(error)[BUDGET_KEY]),
});

export const failurePosition = (error: EApiError): { line: number | null; column: number | null } => ({
	line: count(detailsRecord(error)[LINE_KEY]),
	column: count(detailsRecord(error)[COLUMN_KEY]),
});

export const failureModel = (error: EApiError): string | null => text(detailsRecord(error)[MODEL_KEY]);

export const failureHandover = (error: EApiError): string | null => {
	const handover = detailsRecord(error)[HANDOVER_KEY];
	return typeof handover === "object" && handover !== null
		? text((handover as Record<string, unknown>)[REASON_TEXT_KEY])
		: null;
};

export const failureSliceTables = (error: EApiError): string[] => {
	const slice = detailsRecord(error)[SLICE_KEY];
	return typeof slice === "object" && slice !== null
		? list<string>((slice as Record<string, unknown>)[TABLES_KEY])
		: [];
};

export const lastAttemptSql = (attempts: TAttempt[]): string | null => A.last(attempts)?.sql ?? null;
