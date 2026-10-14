import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Pill } from "../../../components/pill";
import { TONE } from "../../../components/tone";
import { formatMs, formatNumber } from "../../../lib/format";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import { NOTICE_CODE, PROVENANCE } from "../../../shared/domain";
import type { TAnswer, TNotice } from "../../../shared/types/answer";
import styles from "./answer.module.css";

type TAnswerSummaryProps = { answer: TAnswer };

export const AnswerSummary: FC<TAnswerSummaryProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	const { locale } = usePreferences();
	const answer = props.answer;
	const scoped = A.some(answer.notices, (notice: TNotice): boolean => notice.code === NOTICE_CODE.ROW_SCOPE);
	const provenance = match(answer.provenance)
		.with(PROVENANCE.PLANNER, (): ReactElement => <Pill tone={TONE.ACCENT}>{copy.PROVENANCE_PLANNER}</Pill>)
		.with(
			PROVENANCE.MODEL,
			(): ReactElement => (
				<Pill tone={TONE.GUARDRAIL}>{`${copy.PROVENANCE_MODEL} ${answer.provenance_label}`}</Pill>
			),
		)
		.with(PROVENANCE.USER, (): ReactElement => <Pill tone={TONE.NEUTRAL}>{copy.PROVENANCE_USER}</Pill>)
		.exhaustive();
	return (
		<section className={styles.summary} aria-label={copy.ANSWER}>
			{answer.headline ? <p className={styles.headline}>{answer.headline}</p> : null}
			<div className={styles.meta}>
				{provenance}
				<Pill tone={scoped ? TONE.GUARDRAIL : TONE.NEUTRAL}>
					{`${copy.SCOPE}: ${scoped ? answer.scope : copy.SCOPE_ALL}`}
				</Pill>
				{answer.cached ? <Pill tone={TONE.PASS}>{copy.CACHED}</Pill> : null}
				<span className={styles.metaFigure}>{`${formatNumber(answer.row_count, locale)} ${copy.ROWS}`}</span>
				<span className={styles.metaFigure}>{formatMs(answer.elapsed_ms, locale)}</span>
				{answer.truncated ? <Pill tone={TONE.GUARDRAIL}>{copy.TRUNCATED}</Pill> : null}
			</div>
		</section>
	);
};
