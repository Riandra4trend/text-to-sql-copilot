import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../../app/_hooks/use-preferences";
import type { EApiError } from "../../../lib/api-error";
import { failureHandover, failureModel, failureProvenance, failureSliceTables } from "../../../lib/failure";
import { ERROR_MESSAGE } from "../../../messages/errors/message";
import { ERROR_CODE, PROVENANCE } from "../../../shared/domain";
import styles from "./failure.module.css";

type TFailurePathProps = { error: EApiError };

const SEPARATOR = ", ";

export const FailurePath: FC<TFailurePathProps> = (props): ReactElement | null => {
	const copy = useCopy(ERROR_MESSAGE);
	const ending = props.error.code === ERROR_CODE.ATTEMPTS_EXHAUSTED ? copy.PATH_FAILED : copy.PATH_REFUSED;
	return match(failureProvenance(props.error))
		.with(
			PROVENANCE.MODEL,
			(): ReactElement => (
				<div className={styles.path}>
					<p className={styles.pathTitle}>{copy.PATH_TITLE}</p>
					<ol className={styles.steps}>
						<li>
							{copy.PATH_HANDOVER} {failureHandover(props.error)}
						</li>
						<li>
							<strong>{failureModel(props.error)}</strong> {copy.PATH_MODEL}{" "}
							<code className={styles.code}>{A.join(failureSliceTables(props.error), SEPARATOR)}</code>
						</li>
						<li>{ending}</li>
					</ol>
				</div>
			),
		)
		.with(
			PROVENANCE.USER,
			(): ReactElement => (
				<div className={styles.path}>
					<p className={styles.pathTitle}>{copy.PATH_TITLE}</p>
					<p>{copy.PATH_USER}</p>
				</div>
			),
		)
		.otherwise((): null => null);
};
