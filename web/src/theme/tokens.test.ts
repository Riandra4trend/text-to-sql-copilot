import { readFileSync } from "node:fs";
import { join } from "node:path";
import { A, D } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import {
	AA_GRAPHIC_CONTRAST,
	AA_TEXT_CONTRAST,
	CHART_SERIES,
	contrastRatio,
	PALETTE,
	TEXT_PAIRS,
	type TPaletteKey,
} from "./tokens";

const css = readFileSync(join(process.cwd(), "src", "styles", "tokens.css"), "utf-8").toLowerCase();

describe("Analyst paper tokens", (): void => {
	it("defines every palette and chart colour as a CSS variable", (): void => {
		A.forEach([...D.values(PALETTE), ...CHART_SERIES], (hex: string): void => {
			expect(css).toContain(hex);
		});
	});

	it.each(TEXT_PAIRS)(
		"%s text on %s meets WCAG AA",
		(foreground: TPaletteKey, background: TPaletteKey): void => {
			expect(contrastRatio(PALETTE[foreground], PALETTE[background])).toBeGreaterThanOrEqual(
				AA_TEXT_CONTRAST,
			);
		},
	);

	it("keeps every chart series at 3:1 against the panel", (): void => {
		A.forEach(CHART_SERIES, (hex: string): void => {
			expect(contrastRatio(hex, PALETTE.SHEET)).toBeGreaterThanOrEqual(AA_GRAPHIC_CONTRAST);
		});
	});

	it("keeps amber text off the sunken code background, where it would fail AA", (): void => {
		expect(contrastRatio(PALETTE.GUARDRAIL, PALETTE.SUNKEN)).toBeLessThan(AA_TEXT_CONTRAST);
	});

	it("computes the textbook ratio for black on white", (): void => {
		expect(contrastRatio("#000000", "#ffffff")).toBeCloseTo(21, 5);
	});
});
