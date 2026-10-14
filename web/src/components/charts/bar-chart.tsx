import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { formatCompact } from "../../lib/format";
import { niceMax, scaleLinear } from "../../lib/scales";
import type { TValueFormat } from "../../shared/domain";
import type { TLocale } from "../../shared/locale";
import { CHART_SERIES } from "../../theme/tokens";
import styles from "./charts.module.css";
import { useWidth } from "./use-width";

export type TBar = { label: string; value: number };
type TBarChartProps = { bars: TBar[]; format: TValueFormat | null; locale: TLocale; title: string };

const ROW = 28;
const BAR = 16;
const LABEL_SHARE = 0.34;
const NARROW_LABEL_SHARE = 0.44;
const NARROW = 480;
const LABEL_MAX = 190;
const VALUE_GAP = 8;
const VALUE_SPACE = 84;
const TOP = 4;
const CHAR_WIDTH = 6.4;
const ELLIPSIS = "...";

const shorten = (label: string, room: number): string => {
	const limit = Math.max(6, Math.floor(room / CHAR_WIDTH));
	return label.length > limit ? `${label.slice(0, limit - ELLIPSIS.length)}${ELLIPSIS}` : label;
};

export const BarChart: FC<TBarChartProps> = (props): ReactElement => {
	const [ref, width] = useWidth<HTMLDivElement>();
	const share = width < NARROW ? NARROW_LABEL_SHARE : LABEL_SHARE;
	const labelWidth = Math.min(LABEL_MAX, Math.round(width * share));
	const top = A.reduce(props.bars, 0, (max: number, bar: TBar): number => Math.max(max, bar.value));
	const x = scaleLinear(niceMax(top), 0, Math.max(width - labelWidth - VALUE_SPACE, 40));
	const height = TOP * 2 + props.bars.length * ROW;
	return (
		<div ref={ref} className={styles.frame}>
			<svg className={styles.chart} width={width} height={height} role="img" aria-label={props.title}>
				{A.mapWithIndex(props.bars, (index: number, bar: TBar): ReactElement => {
					const y = TOP + index * ROW;
					const barWidth = Math.max(x(Math.max(bar.value, 0)), 1);
					const value = formatCompact(bar.value, props.format, props.locale);
					return (
						<g key={`${bar.label}-${index}`}>
							<title>{`${bar.label}: ${value}`}</title>
							<text className={styles.barLabel} x={labelWidth - VALUE_GAP} y={y + ROW / 2} dy="0.35em">
								{shorten(bar.label, labelWidth - VALUE_GAP)}
							</text>
							<rect
								x={labelWidth}
								y={y + (ROW - BAR) / 2}
								width={barWidth}
								height={BAR}
								rx={2}
								fill={CHART_SERIES[0]}
							/>
							<text
								className={styles.barValue}
								x={labelWidth + barWidth + VALUE_GAP}
								y={y + ROW / 2}
								dy="0.35em"
							>
								{value}
							</text>
						</g>
					);
				})}
			</svg>
		</div>
	);
};
