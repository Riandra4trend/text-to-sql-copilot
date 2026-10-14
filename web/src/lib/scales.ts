import { A } from "@mobily/ts-belt";

const NICE_STEPS = [1, 2, 2.5, 5, 10] as const;
const DEFAULT_TICKS = 4;
const BASE = 10;

export const niceMax = (value: number): number => {
	if (value <= 0) {
		return 1;
	}
	const magnitude = BASE ** Math.floor(Math.log10(value));
	const step = A.find(NICE_STEPS, (candidate: number): boolean => candidate * magnitude >= value) ?? BASE;
	return step * magnitude;
};

export const ticks = (max: number, count = DEFAULT_TICKS): number[] =>
	A.makeWithIndex(count + 1, (index: number): number => (max / count) * index) as number[];

export type TScale = (value: number) => number;

export const scaleLinear =
	(domainMax: number, rangeStart: number, rangeEnd: number): TScale =>
	(value: number): number =>
		rangeStart + ((rangeEnd - rangeStart) * value) / (domainMax || 1);
