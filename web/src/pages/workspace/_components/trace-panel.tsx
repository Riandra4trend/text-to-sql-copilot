import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { formatMs, formatNumber } from "../../../lib/format";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import type { TAnswer, TRetrievedItem, TTraceStep } from "../../../shared/types/answer";
import styles from "./answer.module.css";

type TTracePanelProps = { answer: TAnswer };
type TCopy = (typeof ANSWER_MESSAGE)["en"];

const STAGE = {
	NORMALISE: "normalise",
	PLAN: "plan",
	RETRIEVE: "retrieve",
	COMPILE: "compile",
	GENERATE: "generate",
	GUARD: "guard",
	COST: "cost",
	EXECUTE: "execute",
	ANSWER: "answer",
} as const;
const MAX_RETRIEVED = 5;

const stageLabel = (stage: string, copy: Record<keyof TCopy, string>): string =>
	match(stage)
		.with(STAGE.NORMALISE, (): string => copy.STAGE_NORMALISE)
		.with(STAGE.PLAN, (): string => copy.STAGE_PLAN)
		.with(STAGE.RETRIEVE, (): string => copy.STAGE_RETRIEVE)
		.with(STAGE.COMPILE, (): string => copy.STAGE_COMPILE)
		.with(STAGE.GENERATE, (): string => copy.STAGE_GENERATE)
		.with(STAGE.GUARD, (): string => copy.STAGE_GUARD)
		.with(STAGE.COST, (): string => copy.STAGE_COST)
		.with(STAGE.EXECUTE, (): string => copy.STAGE_EXECUTE)
		.with(STAGE.ANSWER, (): string => copy.STAGE_ANSWER)
		.otherwise((): string => stage);

export const TracePanel: FC<TTracePanelProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	const { locale } = usePreferences();
	return (
		<Panel
			title={copy.TRACE}
			actions={<span className={styles.mono}>{formatMs(props.answer.elapsed_ms, locale)}</span>}
		>
			<ol className={styles.trace}>
				{A.mapWithIndex(
					props.answer.trace,
					(index: number, step: TTraceStep): ReactElement => (
						<li key={`${step.stage}-${index}`} className={styles.traceStep}>
							<span className={styles.traceStage}>{stageLabel(step.stage, copy)}</span>
							<span className={styles.traceDetail}>{step.detail}</span>
							<span className={styles.mono}>{formatMs(step.ms, locale)}</span>
						</li>
					),
				)}
			</ol>
			{A.isEmpty(props.answer.retrieval) ? null : (
				<div className={styles.retrieved}>
					<p className={styles.label}>{copy.RETRIEVED}</p>
					{A.map(
						A.take(props.answer.retrieval, MAX_RETRIEVED),
						(item: TRetrievedItem): ReactElement => (
							<span key={`${item.kind}-${item.name}`} className={styles.tag}>
								{`${item.name} ${formatNumber(item.score, locale, 1)}`}
							</span>
						),
					)}
				</div>
			)}
		</Panel>
	);
};
