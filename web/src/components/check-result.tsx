import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../app/_hooks/use-preferences";
import type { TCheck } from "../lib/check-state";
import { errorTitle } from "../lib/error-copy";
import { failureViolations } from "../lib/failure";
import { formatNumber } from "../lib/format";
import { ERROR_MESSAGE } from "../messages/errors/message";
import { SQL_MESSAGE } from "../messages/sql/message";
import { VIEW } from "../shared/view";
import styles from "./check-result.module.css";
import { SqlView } from "./sql-view";
import { ViolationList } from "./violation-list";

type TCheckResultProps = { state: TCheck };

export const CheckResult: FC<TCheckResultProps> = (props): ReactElement | null => {
	const copy = useCopy(SQL_MESSAGE);
	const errors = useCopy(ERROR_MESSAGE);
	const { locale } = usePreferences();
	return match(props.state)
		.with({ view: VIEW.IDLE }, (): null => null)
		.with(
			{ view: VIEW.READY },
			(state): ReactElement => (
				<div className={styles.check} role="status">
					<p className={styles.checkTitle}>{copy.CHECK_PASSED}</p>
					<SqlView
						sql={state.result.sql}
						injected={state.result.injected}
						label={copy.EXECUTED}
						injectedLabel={copy.INJECTED}
					/>
					<p className={styles.legend}>
						{`${copy.ESTIMATE}: ${formatNumber(state.result.cost.peak_rows, locale)} ${copy.ESTIMATE_ROWS}`}
					</p>
				</div>
			),
		)
		.with(
			{ view: VIEW.ERROR },
			(state): ReactElement => (
				<div className={styles.check} role="alert">
					<p className={styles.checkTitle}>{errorTitle(state.error.code, errors)}</p>
					<ViolationList violations={failureViolations(state.error)} />
				</div>
			),
		)
		.exhaustive();
};
