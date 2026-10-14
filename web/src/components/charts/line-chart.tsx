import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { formatCompact } from "../../lib/format";
import { niceMax, scaleLinear, ticks } from "../../lib/scales";
import type { TValueFormat } from "../../shared/domain";
import type { TLocale } from "../../shared/locale";
import { CHART_SERIES } from "../../theme/tokens";
import styles from "./charts.module.css";
import { useWidth } from "./use-width";

export type TSeries = { name: string; values: Array<number | null> };
type TLineChartProps = {
	labels: string[];
	series: TSeries[];
	format: TValueFormat | null;
	locale: TLocale;
	title: string;
};
type TPoint = { cx: number; cy: number; value: number };
type TScale = (value: number) => number;

const HEIGHT = 250;
const LEFT = 72;
const RIGHT_WIDE = 96;
const RIGHT_NARROW = 56;
const NARROW = 480;
const TOP = 14;
const BOTTOM = 30;
const LABEL_SPACING = 72;
const POINT = 3;
const LABEL_OFFSET = 8;
const SPACE = " ";
const COMMA = ",";

const colorOf = (index: number): string => CHART_SERIES[index % CHART_SERIES.length] ?? CHART_SERIES[0];

const toPoints = (values: Array<number | null>, x: TScale, y: TScale): TPoint[] =>
	A.reduceWithIndex(
		values,
		[] as TPoint[],
		(points: TPoint[], value: number | null, index: number): TPoint[] =>
			value === null ? points : [...points, { cx: x(index), cy: y(value), value }],
	);

const highest = (series: TSeries[]): number =>
	A.reduce(series, 0, (max: number, item: TSeries): number =>
		A.reduce(item.values, max, (inner: number, value: number | null): number => Math.max(inner, value ?? 0)),
	);

export const LineChart: FC<TLineChartProps> = (props): ReactElement => {
	const [ref, width] = useWidth<HTMLDivElement>();
	const right = width < NARROW ? RIGHT_NARROW : RIGHT_WIDE;
	const top = niceMax(highest(props.series));
	const y = scaleLinear(top, HEIGHT - BOTTOM, TOP);
	const count = props.labels.length;
	const step = count > 1 ? (width - LEFT - right) / (count - 1) : 0;
	const x = (index: number): number => (count > 1 ? LEFT + index * step : (LEFT + width - right) / 2);
	const fit = Math.max(2, Math.floor((width - LEFT - right) / LABEL_SPACING));
	const every = Math.max(1, Math.ceil(count / fit));
	return (
		<div ref={ref} className={styles.frame}>
			<svg className={styles.chart} width={width} height={HEIGHT} role="img" aria-label={props.title}>
				{A.map(
					ticks(top),
					(tick: number): ReactElement => (
						<g key={tick}>
							<line className={styles.grid} x1={LEFT} x2={width - right} y1={y(tick)} y2={y(tick)} />
							<text className={styles.axis} x={LEFT - LABEL_OFFSET} y={y(tick)} dy="0.35em" textAnchor="end">
								{formatCompact(tick, props.format, props.locale)}
							</text>
						</g>
					),
				)}
				{A.mapWithIndex(props.labels, (index: number, label: string): ReactElement | null =>
					index % every === 0 || index === count - 1 ? (
						<text
							key={label}
							className={styles.axis}
							x={x(index)}
							y={HEIGHT - LABEL_OFFSET}
							textAnchor="middle"
						>
							{label}
						</text>
					) : null,
				)}
				{A.mapWithIndex(props.series, (index: number, series: TSeries): ReactElement => {
					const points = toPoints(series.values, x, y);
					const path = A.join(
						A.map(points, (point: TPoint): string => `${point.cx}${COMMA}${point.cy}`),
						SPACE,
					);
					const last = A.last(points);
					return (
						<g key={series.name} color={colorOf(index)}>
							<title>{series.name}</title>
							<polyline className={styles.line} points={path} stroke="currentColor" />
							{A.map(
								points,
								(point: TPoint): ReactElement => (
									<circle key={point.cx} cx={point.cx} cy={point.cy} r={POINT} fill="currentColor" />
								),
							)}
							{last ? (
								<text
									className={styles.direct}
									x={last.cx + LABEL_OFFSET}
									y={last.cy}
									dy="0.35em"
									fill="currentColor"
								>
									{props.series.length > 1
										? series.name
										: formatCompact(last.value, props.format, props.locale)}
								</text>
							) : null}
						</g>
					);
				})}
			</svg>
		</div>
	);
};
