import { A, D } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import chart from "../../../components/charts/charts.module.css";
import { useWidth } from "../../../components/charts/use-width";
import { Panel } from "../../../components/panel";
import { EVALUATION_MESSAGE } from "../../../messages/evaluation/message";
import type { TCategorySummary } from "../../../shared/types/catalog";
import { CHART_SERIES } from "../../../theme/tokens";
import styles from "./category-chart.module.css";

type TCategoryChartProps = { categories: TCategorySummary[] };
type TEvalCopy = Record<keyof (typeof EVALUATION_MESSAGE)["en"], string>;

const ROW = 30;
const BAR = 16;
const LABEL = 132;
const VALUE = 52;
const GAP = 8;
const MIN_SPAN = 40;
const CORRECT_COLOR = CHART_SERIES[2];
const WRONG_COLOR = CHART_SERIES[1];
const OF = "/";
const LIST = ", ";

const label = (category: string, copy: TEvalCopy): string =>
	D.get(copy, category as keyof TEvalCopy) ?? category;

const describe = (category: TCategorySummary, copy: TEvalCopy): string =>
	`${label(category.category, copy)}: ${category.correct} ${copy.CORRECT}${LIST}${category.covered} ${copy.COMPILED}${LIST}${category.cases} ${copy.CASES}`;

export const CategoryChart: FC<TCategoryChartProps> = (props): ReactElement => {
	const copy = useCopy(EVALUATION_MESSAGE);
	const [ref, width] = useWidth<HTMLDivElement>();
	const span = Math.max(width - LABEL - VALUE, MIN_SPAN);
	const height = props.categories.length * ROW + 4;
	return (
		<Panel title={copy.BY_CATEGORY}>
			<div ref={ref} className={chart.frame}>
				<svg className={chart.chart} width={width} height={height} role="img" aria-label={copy.BY_CATEGORY}>
					{A.mapWithIndex(props.categories, (index: number, category: TCategorySummary): ReactElement => {
						const y = index * ROW + (ROW - BAR) / 2;
						const unit = category.cases ? span / category.cases : 0;
						const wrong = category.covered - category.correct;
						return (
							<g key={category.category}>
								<title>{describe(category, copy)}</title>
								<text className={chart.barLabel} x={LABEL - GAP} y={y + BAR / 2} dy="0.35em">
									{label(category.category, copy)}
								</text>
								<rect className={styles.track} x={LABEL} y={y} width={span} height={BAR} rx={2} />
								<rect
									x={LABEL}
									y={y}
									width={unit * category.correct}
									height={BAR}
									rx={2}
									fill={CORRECT_COLOR}
								/>
								<rect
									x={LABEL + unit * category.correct}
									y={y}
									width={unit * wrong}
									height={BAR}
									fill={WRONG_COLOR}
								/>
								<text className={chart.barValue} x={LABEL + span + GAP} y={y + BAR / 2} dy="0.35em">
									{`${category.correct}${OF}${category.cases}`}
								</text>
							</g>
						);
					})}
				</svg>
			</div>
			<div className={styles.legend}>
				<span className={styles.item}>
					<span className={styles.correct} />
					{copy.correct}
				</span>
				<span className={styles.item}>
					<span className={styles.wrong} />
					{copy.incorrect}
				</span>
				<span className={styles.item}>
					<span className={styles.handed} />
					{copy.not_covered}
				</span>
			</div>
		</Panel>
	);
};
