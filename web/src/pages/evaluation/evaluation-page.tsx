import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../../app/_hooks/use-preferences";
import { LoadingState } from "../../components/loading-state";
import { PageHeader } from "../../components/page-header";
import { Panel } from "../../components/panel";
import { StatePanel } from "../../components/states";
import { TONE } from "../../components/tone";
import { errorTitle } from "../../lib/error-copy";
import { formatDateTime } from "../../lib/format";
import { APP_MESSAGE } from "../../messages/app/message";
import { ERROR_MESSAGE } from "../../messages/errors/message";
import { EVALUATION_MESSAGE } from "../../messages/evaluation/message";
import { MIDDLE_DOT, VERSION_PREFIX } from "../../shared/text";
import { VIEW } from "../../shared/view";
import { CaseTable } from "./_components/case-table";
import { CategoryChart } from "./_components/category-chart";
import styles from "./_components/evaluation.module.css";
import { GuardrailCaseTable } from "./_components/guardrail-case-table";
import { SummaryTiles } from "./_components/summary-tiles";
import { useEvaluation } from "./_hooks/use-evaluation";

const LOADING_LINES = 4;

const EvaluationPage: FC = (): ReactElement => {
	const copy = useCopy(EVALUATION_MESSAGE);
	const app = useCopy(APP_MESSAGE);
	const errors = useCopy(ERROR_MESSAGE);
	const { locale } = usePreferences();
	const state = useEvaluation();
	return (
		<>
			<PageHeader title={copy.TITLE} subtitle={copy.SUBTITLE} />
			{match(state)
				.with(
					{ view: VIEW.LOADING },
					(): ReactElement => (
						<Panel>
							<LoadingState label={app.LOADING} lines={LOADING_LINES} />
						</Panel>
					),
				)
				.with(
					{ view: VIEW.ERROR },
					(failed): ReactElement => (
						<StatePanel
							tone={TONE.ERROR}
							title={errorTitle(failed.error.code, errors)}
							body={errors.GENERIC_BODY}
						>
							<button type="button" className={styles.retry} onClick={failed.retry}>
								{app.RETRY}
							</button>
						</StatePanel>
					),
				)
				.with(
					{ view: VIEW.READY },
					(ready): ReactElement => (
						<div className={styles.stack}>
							<p className={styles.meta}>
								{`${copy.RUN_AT} ${formatDateTime(ready.report.generated_at, locale)}${MIDDLE_DOT}${ready.report.mode}${MIDDLE_DOT}${VERSION_PREFIX}${ready.report.version}`}
							</p>
							<SummaryTiles summary={ready.report.summary} />
							<p className={styles.note}>{copy.HELDOUT_NOTE}</p>
							<div className={styles.pair}>
								<CategoryChart categories={ready.report.categories} />
								<GuardrailCaseTable cases={ready.report.guardrails} />
							</div>
							<CaseTable cases={ready.report.cases} />
						</div>
					),
				)
				.exhaustive()}
		</>
	);
};

export default EvaluationPage;
