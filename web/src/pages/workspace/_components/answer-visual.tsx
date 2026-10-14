import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { BarChart } from "../../../components/charts/bar-chart";
import chartStyles from "../../../components/charts/charts.module.css";
import { LineChart } from "../../../components/charts/line-chart";
import { formatMeasure, NOT_SET } from "../../../lib/format";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import { CHART_KIND } from "../../../shared/domain";
import type { TAnswer } from "../../../shared/types/answer";
import { barData, kpiFigures, lineData, type TKpiFigure } from "../_utils/chart-data";
import styles from "./answer.module.css";

type TAnswerVisualProps = { answer: TAnswer };

export const AnswerVisual: FC<TAnswerVisualProps> = (props): ReactElement | null => {
	const copy = useCopy(ANSWER_MESSAGE);
	const { locale } = usePreferences();
	const answer = props.answer;
	const title = answer.headline ?? copy.CHART;
	return match(answer.chart.kind)
		.with(
			CHART_KIND.KPI,
			(): ReactElement => (
				<div className={chartStyles.kpi}>
					{A.map(
						kpiFigures(answer),
						(figure: TKpiFigure): ReactElement => (
							<div key={figure.column.name}>
								<div className={chartStyles.kpiValue}>
									{figure.value === null
										? NOT_SET
										: formatMeasure(figure.value, figure.column.format, locale)}
								</div>
								<div className={chartStyles.kpiLabel}>{figure.label}</div>
							</div>
						),
					)}
				</div>
			),
		)
		.with(CHART_KIND.BAR, (): ReactElement => {
			const data = barData(answer);
			return data ? (
				<BarChart bars={data.bars} format={data.column.format} locale={locale} title={title} />
			) : (
				<p className={styles.muted}>{copy.CHART_EMPTY}</p>
			);
		})
		.with(CHART_KIND.LINE, (): ReactElement => {
			const data = lineData(answer, locale);
			return data ? (
				<LineChart
					labels={data.labels}
					series={data.series}
					format={data.column.format}
					locale={locale}
					title={title}
				/>
			) : (
				<p className={styles.muted}>{copy.CHART_EMPTY}</p>
			);
		})
		.with(CHART_KIND.TABLE, (): null => null)
		.exhaustive();
};
