import { A } from "@mobily/ts-belt";

export const PALETTE = {
	PAPER: "#fbfaf7",
	SHEET: "#ffffff",
	SUNKEN: "#f4f2ed",
	INK: "#1f2328",
	MUTED: "#59636e",
	ACCENT: "#4338ca",
	ACCENT_SOFT: "#eef0fd",
	ON_ACCENT: "#ffffff",
	GUARDRAIL: "#b45309",
	GUARDRAIL_SOFT: "#fdf3e5",
	ERROR: "#b42318",
	ERROR_SOFT: "#fdecea",
	PASS: "#17703f",
	PASS_SOFT: "#e7f4ec",
	SQL_KEYWORD: "#4338ca",
	SQL_FUNCTION: "#7e22ce",
	SQL_STRING: "#0f6b4b",
	SQL_NUMBER: "#a1430b",
} as const;

export type TPaletteKey = keyof typeof PALETTE;

export const CHART_SERIES = ["#0072b2", "#d55e00", "#009e73", "#cc79a7", "#000000"] as const;

export const AA_TEXT_CONTRAST = 4.5;
export const AA_GRAPHIC_CONTRAST = 3;

export const TEXT_PAIRS: ReadonlyArray<readonly [TPaletteKey, TPaletteKey]> = [
	["INK", "PAPER"],
	["INK", "SHEET"],
	["INK", "SUNKEN"],
	["INK", "GUARDRAIL_SOFT"],
	["MUTED", "PAPER"],
	["MUTED", "SHEET"],
	["MUTED", "SUNKEN"],
	["MUTED", "ACCENT_SOFT"],
	["ACCENT", "SHEET"],
	["ACCENT", "ACCENT_SOFT"],
	["ON_ACCENT", "ACCENT"],
	["GUARDRAIL", "SHEET"],
	["GUARDRAIL", "PAPER"],
	["GUARDRAIL", "GUARDRAIL_SOFT"],
	["ERROR", "SHEET"],
	["ERROR", "ERROR_SOFT"],
	["PASS", "SHEET"],
	["PASS", "PASS_SOFT"],
	["SQL_KEYWORD", "SUNKEN"],
	["SQL_FUNCTION", "SUNKEN"],
	["SQL_STRING", "SUNKEN"],
	["SQL_NUMBER", "SUNKEN"],
];

const HEX_RADIX = 16;
const CHANNEL_MAX = 255;
const LINEAR_THRESHOLD = 0.03928;
const LINEAR_DIVISOR = 12.92;
const GAMMA_OFFSET = 0.055;
const GAMMA_DIVISOR = 1.055;
const GAMMA = 2.4;
const LUMA = [0.2126, 0.7152, 0.0722] as const;
const FLARE = 0.05;
const CHANNEL_STARTS = [1, 3, 5] as const;

const linear = (channel: number): number =>
	channel <= LINEAR_THRESHOLD
		? channel / LINEAR_DIVISOR
		: ((channel + GAMMA_OFFSET) / GAMMA_DIVISOR) ** GAMMA;

export const luminance = (hex: string): number => {
	const channels = A.map(CHANNEL_STARTS, (start: number): number =>
		linear(Number.parseInt(hex.slice(start, start + 2), HEX_RADIX) / CHANNEL_MAX),
	);
	return A.reduce(A.zip(channels, LUMA), 0, (sum: number, pair: readonly [number, number]): number => {
		return sum + pair[0] * pair[1];
	});
};

export const contrastRatio = (first: string, second: string): number => {
	const [light, dark] = A.sort(
		[luminance(first), luminance(second)],
		(a: number, b: number): number => b - a,
	);
	return ((light ?? 0) + FLARE) / ((dark ?? 0) + FLARE);
};
