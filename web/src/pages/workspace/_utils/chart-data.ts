import { A } from "@mobily/ts-belt";
import type { TBar } from "../../../components/charts/bar-chart";
import type { TSeries } from "../../../components/charts/line-chart";
import { formatDate } from "../../../lib/format";
import type { TLocale } from "../../../shared/locale";
import type { TAnswer, TAnswerColumn, TCell } from "../../../shared/types/answer";

export type TKpiFigure = { label: string; column: TAnswerColumn; value: number | null };
export type TLineData = { labels: string[]; series: TSeries[]; column: TAnswerColumn };
export type TBarData = { bars: TBar[]; column: TAnswerColumn };

const MAX_BARS = 40;

const indexOf = (answer: TAnswer, name: string | null): number =>
	name === null
		? -1
		: (A.getIndexBy(answer.columns, (column: TAnswerColumn): boolean => column.name === name) ?? -1);

const columnAt = (answer: TAnswer, name: string | null): TAnswerColumn | undefined =>
	A.find(answer.columns, (column: TAnswerColumn): boolean => column.name === name) ?? undefined;

const numberAt = (row: TCell[], index: number): number | null => {
	const value = row[index];
	return typeof value === "number" ? value : null;
};

export const kpiFigures = (answer: TAnswer): TKpiFigure[] =>
	A.filterMap(answer.chart.y, (name: string): TKpiFigure | undefined => {
		const column = columnAt(answer, name);
		const first = A.head(answer.rows);
		return column && first
			? { label: column.label, column, value: numberAt(first, indexOf(answer, name)) }
			: undefined;
	}) as TKpiFigure[];

export const barData = (answer: TAnswer): TBarData | null => {
	const measure = columnAt(answer, A.head(answer.chart.y) ?? null);
	const xIndex = indexOf(answer, answer.chart.x);
	if (!measure || xIndex < 0) {
		return null;
	}
	const yIndex = indexOf(answer, measure.name);
	const bars = A.map(
		A.take(answer.rows, MAX_BARS),
		(row: TCell[]): TBar => ({
			label: String(row[xIndex] ?? ""),
			value: numberAt(row, yIndex) ?? 0,
		}),
	);
	return { bars: A.sort(bars, (a: TBar, b: TBar): number => b.value - a.value) as TBar[], column: measure };
};

export const lineData = (answer: TAnswer, locale: TLocale): TLineData | null => {
	const xIndex = indexOf(answer, answer.chart.x);
	const measure = columnAt(answer, A.head(answer.chart.y) ?? null);
	if (xIndex < 0 || !measure) {
		return null;
	}
	const yIndex = indexOf(answer, measure.name);
	const seriesIndex = indexOf(answer, answer.chart.series);
	const buckets = A.uniq(A.map(answer.rows, (row: TCell[]): string => String(row[xIndex]))) as string[];
	const sorted = A.sort(buckets, (a: string, b: string): number => a.localeCompare(b)) as string[];
	const names =
		seriesIndex < 0
			? [measure.label]
			: (A.uniq(A.map(answer.rows, (row: TCell[]): string => String(row[seriesIndex]))) as string[]);
	const series = A.map(
		names,
		(name: string): TSeries => ({
			name,
			values: A.map(sorted, (bucket: string): number | null => {
				const row = A.find(
					answer.rows,
					(candidate: TCell[]): boolean =>
						String(candidate[xIndex]) === bucket &&
						(seriesIndex < 0 || String(candidate[seriesIndex]) === name),
				);
				return row ? numberAt(row, yIndex) : null;
			}) as Array<number | null>,
		}),
	) as TSeries[];
	const grain = answer.chart.x ?? undefined;
	return {
		labels: A.map(sorted, (bucket: string): string => formatDate(bucket, locale, grain)) as string[],
		series,
		column: measure,
	};
};
