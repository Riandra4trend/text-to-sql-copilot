import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { KpiTile } from "../../../components/kpi-tile";
import { formatNumber, formatPercent } from "../../../lib/format";
import { EVALUATION_MESSAGE } from "../../../messages/evaluation/message";
import type { TEvalSummary } from "../../../shared/types/catalog";
import styles from "./evaluation.module.css";

type TSummaryTilesProps = { summary: TEvalSummary };

const OF = " / ";
const PERCENT_DIGITS = 1;

export const SummaryTiles: FC<TSummaryTilesProps> = (props): ReactElement => {
	const copy = useCopy(EVALUATION_MESSAGE);
	const { locale } = usePreferences();
	const summary = props.summary;
	const ratio = (part: number, whole: number): string =>
		`${formatNumber(part, locale)}${OF}${formatNumber(whole, locale)} ${copy.COVERAGE_NOTE}`;
	return (
		<div className={styles.tiles}>
			<KpiTile
				label={copy.COVERAGE}
				value={formatPercent(summary.coverage, locale, PERCENT_DIGITS)}
				note={ratio(summary.covered, summary.answerable)}
			/>
			<KpiTile
				label={copy.ACCURACY_COVERED}
				value={formatPercent(summary.accuracy_covered, locale, PERCENT_DIGITS)}
				note={`${formatNumber(summary.correct, locale)}${OF}${formatNumber(summary.covered, locale)} ${copy.ACCURACY_COVERED_NOTE}`}
			/>
			<KpiTile
				label={copy.ACCURACY_OVERALL}
				value={formatPercent(summary.accuracy_overall, locale, PERCENT_DIGITS)}
				note={copy.ACCURACY_OVERALL_NOTE}
			/>
			<KpiTile
				label={copy.SCOPE_GATE}
				value={summary.scope_gate_passed ? copy.GATE_PASSED : copy.GATE_FAILED}
				note={copy.SCOPE_NOTE}
			/>
			<KpiTile
				label={copy.GUARDRAIL_CASES}
				value={`${formatNumber(summary.guardrail_passed, locale)}${OF}${formatNumber(summary.guardrail_cases, locale)}`}
				note={copy.GUARDRAIL_NOTE}
			/>
		</div>
	);
};
