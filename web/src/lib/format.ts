import { A } from "@mobily/ts-belt";
import { match, P } from "ts-pattern";
import { COLUMN_KIND, type TColumnKind, type TValueFormat, VALUE_FORMAT } from "../shared/domain";
import { LOCALE_TAG, type TLocale } from "../shared/locale";

export const NOT_SET = "-";
const RUPIAH = "Rp";
const PERCENT_SIGN = "%";
const MILLISECONDS = "ms";
const HUNDRED = 100;
const GRAIN = { WEEK: "week", MONTH: "month", QUARTER: "quarter", YEAR: "year" } as const;
const QUARTER_PREFIX = "Q";
const MIDNIGHT_UTC = "T00:00:00Z";
const ISO_DATE_LENGTH = 10;
const SCALE: Record<TLocale, ReadonlyArray<readonly [number, string]>> = {
	en: [
		[1e12, "T"],
		[1e9, "B"],
		[1e6, "M"],
		[1e3, "K"],
	],
	id: [
		[1e12, " T"],
		[1e9, " M"],
		[1e6, " jt"],
		[1e3, " rb"],
	],
};

type TCellInput = { value: unknown; kind: TColumnKind; format: TValueFormat | null; name: string };

export const formatNumber = (value: number, locale: TLocale, digits = 0): string =>
	new Intl.NumberFormat(LOCALE_TAG[locale], {
		maximumFractionDigits: digits,
		minimumFractionDigits: digits,
	}).format(value);

export const formatPercent = (ratio: number, locale: TLocale, digits = 2): string =>
	`${formatNumber(ratio * HUNDRED, locale, digits)}${PERCENT_SIGN}`;

export const formatRupiah = (value: number, locale: TLocale): string =>
	`${RUPIAH} ${formatNumber(value, locale)}`;

export const formatCompact = (value: number, format: TValueFormat | null, locale: TLocale): string => {
	if (format === VALUE_FORMAT.PERCENT) {
		return formatPercent(value, locale, 1);
	}
	const scale = A.find(
		SCALE[locale],
		(entry: readonly [number, string]): boolean => Math.abs(value) >= entry[0],
	);
	const text = scale
		? `${formatNumber(value / scale[0], locale, 1)}${scale[1]}`
		: formatNumber(value, locale);
	return format === VALUE_FORMAT.IDR ? `${RUPIAH} ${text}` : text;
};

export const formatMeasure = (value: number, format: TValueFormat | null, locale: TLocale): string =>
	match(format)
		.with(VALUE_FORMAT.IDR, (): string => formatRupiah(value, locale))
		.with(VALUE_FORMAT.PERCENT, (): string => formatPercent(value, locale))
		.with(VALUE_FORMAT.COUNT, VALUE_FORMAT.UNITS, (): string => formatNumber(value, locale))
		.otherwise((): string => formatNumber(value, locale, Number.isInteger(value) ? 0 : 2));

const monthName = (date: Date, locale: TLocale): string =>
	new Intl.DateTimeFormat(LOCALE_TAG[locale], { month: "short", timeZone: "UTC" }).format(date);

export const formatDate = (iso: string, locale: TLocale, grain?: string): string => {
	const date = new Date(`${iso.slice(0, ISO_DATE_LENGTH)}${MIDNIGHT_UTC}`);
	if (Number.isNaN(date.getTime())) {
		return iso;
	}
	const year = date.getUTCFullYear();
	return match(grain)
		.with(GRAIN.YEAR, (): string => `${year}`)
		.with(GRAIN.QUARTER, (): string => `${QUARTER_PREFIX}${Math.floor(date.getUTCMonth() / 3) + 1} ${year}`)
		.with(GRAIN.MONTH, (): string => `${monthName(date, locale)} ${year}`)
		.otherwise((): string => `${date.getUTCDate()} ${monthName(date, locale)} ${year}`);
};

export const formatCell = (input: TCellInput, locale: TLocale): string =>
	match(input)
		.with({ value: P.nullish }, (): string => NOT_SET)
		.with({ kind: COLUMN_KIND.NUMBER, value: P.number }, (cell): string =>
			formatMeasure(cell.value, cell.format, locale),
		)
		.with({ kind: P.union(COLUMN_KIND.DATE, COLUMN_KIND.TIMESTAMP), value: P.string }, (cell): string =>
			formatDate(cell.value, locale, cell.name),
		)
		.otherwise((cell): string => String(cell.value));

export const formatDateTime = (iso: string, locale: TLocale): string =>
	new Intl.DateTimeFormat(LOCALE_TAG[locale], { dateStyle: "medium", timeStyle: "short" }).format(
		new Date(iso),
	);

export const formatMs = (ms: number, locale: TLocale): string =>
	`${formatNumber(ms, locale, ms < 10 ? 1 : 0)} ${MILLISECONDS}`;

export const isWeekGrain = (name: string): boolean => name === GRAIN.WEEK;
