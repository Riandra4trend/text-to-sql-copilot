import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { ResultTable } from "../../../components/result-table";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import { CHART_KIND } from "../../../shared/domain";
import type { TAnswer } from "../../../shared/types/answer";
import type { TWorkspace } from "../_hooks/use-workspace";
import styles from "./answer.module.css";
import { AnswerSummary } from "./answer-summary";
import { AnswerVisual } from "./answer-visual";
import { AttemptsPanel } from "./attempts-panel";
import { ExplanationPanel } from "./explanation-panel";
import { LineagePanel } from "./lineage-panel";
import { NoticePanel } from "./notice-panel";
import { SqlPanel } from "./sql-panel";
import { TracePanel } from "./trace-panel";
import layout from "./workspace.module.css";

type TAnswerLayoutProps = { answer: TAnswer; workspace: TWorkspace };

export const AnswerLayout: FC<TAnswerLayoutProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	const { locale } = usePreferences();
	const answer = props.answer;
	return (
		<div className={layout.grid}>
			<div className={layout.column}>
				<Panel flush label={copy.ANSWER}>
					<AnswerSummary answer={answer} />
					{answer.chart.kind === CHART_KIND.TABLE ? null : (
						<div className={styles.visual}>
							<AnswerVisual answer={answer} />
						</div>
					)}
				</Panel>
				<Panel title={copy.TABLE} flush>
					{answer.row_count === 0 ? (
						<p className={styles.emptyRows}>{copy.TABLE_EMPTY}</p>
					) : (
						<ResultTable columns={answer.columns} rows={answer.rows} locale={locale} caption={copy.TABLE} />
					)}
				</Panel>
				<ExplanationPanel sentences={answer.explanation} />
			</div>
			<div className={layout.column}>
				<SqlPanel
					executed={answer.sql}
					written={answer.original_sql}
					injected={answer.injected}
					draft={props.workspace.draft}
					onDraft={props.workspace.setDraft}
					onRun={props.workspace.run}
					onCheck={props.workspace.check}
					checkState={props.workspace.checkState}
					checking={props.workspace.checking}
					busy={false}
				/>
				<NoticePanel notices={answer.notices} />
				<AttemptsPanel attempts={answer.attempts} />
				<LineagePanel lineage={answer.lineage} />
				<TracePanel answer={answer} />
			</div>
		</div>
	);
};
