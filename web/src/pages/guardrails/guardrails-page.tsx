import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../app/_hooks/use-preferences";
import { LoadingState } from "../../components/loading-state";
import { PageHeader } from "../../components/page-header";
import { Panel } from "../../components/panel";
import { StatePanel } from "../../components/states";
import { TONE } from "../../components/tone";
import { errorTitle } from "../../lib/error-copy";
import { APP_MESSAGE } from "../../messages/app/message";
import { ERROR_MESSAGE } from "../../messages/errors/message";
import { GUARDRAILS_MESSAGE } from "../../messages/guardrails/message";
import { VIEW } from "../../shared/view";
import styles from "./_components/guardrails.module.css";
import { LimitTiles } from "./_components/limit-tiles";
import { PolicyTable } from "./_components/policy-table";
import { RoleTable } from "./_components/role-table";
import { TryPanel } from "./_components/try-panel";
import { useGuardrails } from "./_hooks/use-guardrails";

const LOADING_LINES = 4;

const GuardrailsPage: FC = (): ReactElement => {
	const copy = useCopy(GUARDRAILS_MESSAGE);
	const app = useCopy(APP_MESSAGE);
	const errors = useCopy(ERROR_MESSAGE);
	const guardrails = useGuardrails();
	const checks = [copy.CHECK_1, copy.CHECK_2, copy.CHECK_3, copy.CHECK_4, copy.CHECK_5, copy.CHECK_6];
	return (
		<>
			<PageHeader title={copy.TITLE} subtitle={copy.SUBTITLE} />
			{match(guardrails.policy)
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
							<LimitTiles policy={ready.policy} />
							<div className={styles.pair}>
								<div className={styles.column}>
									<TryPanel trial={guardrails.trial} onTry={guardrails.tryOut} />
								</div>
								<div className={styles.column}>
									<Panel title={copy.CHECKS}>
										<ol className={styles.checks}>
											{A.map(
												checks,
												(check: string): ReactElement => (
													<li key={check}>{check}</li>
												),
											)}
										</ol>
									</Panel>
									<RoleTable policy={ready.policy} />
									<PolicyTable policy={ready.policy} />
								</div>
							</div>
						</div>
					),
				)
				.exhaustive()}
		</>
	);
};

export default GuardrailsPage;
