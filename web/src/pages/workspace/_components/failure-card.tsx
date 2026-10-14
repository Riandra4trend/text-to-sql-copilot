import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Pill } from "../../../components/pill";
import { TagList } from "../../../components/tag-list";
import { TONE } from "../../../components/tone";
import { ViolationList } from "../../../components/violation-list";
import type { EApiError } from "../../../lib/api-error";
import { errorTitle, humanCode, positionText } from "../../../lib/error-copy";
import {
	failureCost,
	failureMeasures,
	failurePosition,
	failureReason,
	failureSuggestions,
	failureViolations,
} from "../../../lib/failure";
import { formatNumber } from "../../../lib/format";
import { APP_MESSAGE } from "../../../messages/app/message";
import { ERROR_MESSAGE } from "../../../messages/errors/message";
import { ERROR_CODE } from "../../../shared/domain";
import styles from "./failure.module.css";
import { FailurePath } from "./failure-path";

type TFailureCardProps = { error: EApiError };

const GUARDRAIL_CODES: ReadonlyArray<string> = [
	ERROR_CODE.SQL_REFUSED,
	ERROR_CODE.MEASURE_NOT_ALLOWED,
	ERROR_CODE.QUERY_TOO_EXPENSIVE,
	ERROR_CODE.QUESTION_NOT_UNDERSTOOD,
];

export const FailureCard: FC<TFailureCardProps> = (props): ReactElement => {
	const copy = useCopy(ERROR_MESSAGE);
	const app = useCopy(APP_MESSAGE);
	const { locale } = usePreferences();
	const error = props.error;
	const guarded = A.includes(GUARDRAIL_CODES, error.code);
	const body = match(error.code)
		.with(
			ERROR_CODE.QUESTION_NOT_UNDERSTOOD,
			(): ReactElement => (
				<>
					{failureReason(error) ? <p className={styles.reason}>{failureReason(error)}</p> : null}
					<p>{copy.NOT_UNDERSTOOD_BODY}</p>
					{A.isEmpty(failureSuggestions(error)) ? null : (
						<TagList label={copy.TRY_TERMS} items={failureSuggestions(error)} />
					)}
				</>
			),
		)
		.with(
			ERROR_CODE.SQL_REFUSED,
			(): ReactElement => (
				<>
					<p>{copy.REFUSED_BODY}</p>
					<ViolationList violations={failureViolations(error)} />
				</>
			),
		)
		.with(
			ERROR_CODE.MEASURE_NOT_ALLOWED,
			(): ReactElement => (
				<>
					<p>{copy.NOT_ALLOWED_BODY}</p>
					<TagList label={copy.HIDDEN_MEASURES} items={failureMeasures(error)} />
				</>
			),
		)
		.with(ERROR_CODE.QUERY_TOO_EXPENSIVE, (): ReactElement => {
			const cost = failureCost(error);
			return (
				<>
					<p>{copy.EXPENSIVE_BODY}</p>
					<p className={styles.figures}>
						{`${copy.ESTIMATED}: ${formatNumber(cost.peak ?? 0, locale)}`}
						<br />
						{`${copy.BUDGET}: ${formatNumber(cost.budget ?? 0, locale)}`}
					</p>
				</>
			);
		})
		.with(ERROR_CODE.SQL_SYNTAX_ERROR, (): ReactElement => {
			const position = failurePosition(error);
			return <p>{positionText(copy, position.line ?? 1, position.column ?? 1)}</p>;
		})
		.with(ERROR_CODE.QUERY_TIMEOUT, (): ReactElement => <p>{copy.TIMEOUT_BODY}</p>)
		.with(ERROR_CODE.NETWORK_ERROR, (): ReactElement => <p>{copy.OFFLINE_BODY}</p>)
		.otherwise((): ReactElement => <p>{copy.GENERIC_BODY}</p>);
	return (
		<section
			className={guarded ? `${styles.card} ${styles.guarded}` : `${styles.card} ${styles.failed}`}
			role="alert"
		>
			<div className={styles.head}>
				<Pill tone={guarded ? TONE.GUARDRAIL : TONE.ERROR}>{humanCode(error.code)}</Pill>
				<h2 className={styles.title}>{errorTitle(error.code, copy)}</h2>
			</div>
			<div className={styles.body}>{body}</div>
			<FailurePath error={error} />
			{error.requestId ? <p className={styles.reference}>{`${app.REFERENCE}: ${error.requestId}`}</p> : null}
		</section>
	);
};
