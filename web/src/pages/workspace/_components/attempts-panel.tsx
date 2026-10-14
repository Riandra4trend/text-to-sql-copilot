import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { Pill } from "../../../components/pill";
import { TONE } from "../../../components/tone";
import { humanCode } from "../../../lib/error-copy";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import type { TAttempt } from "../../../shared/types/answer";
import styles from "./failure.module.css";

type TAttemptsPanelProps = { attempts: TAttempt[] };

export const AttemptsPanel: FC<TAttemptsPanelProps> = (props): ReactElement | null => {
	const copy = useCopy(ANSWER_MESSAGE);
	if (A.isEmpty(props.attempts)) {
		return null;
	}
	return (
		<Panel title={copy.ATTEMPTS}>
			<ol className={styles.attempts}>
				{A.mapWithIndex(
					props.attempts,
					(index: number, attempt: TAttempt): ReactElement => (
						<li key={index} className={styles.attempt}>
							<span>{`${copy.ATTEMPT} ${index + 1}`}</span>
							{attempt.error_code ? (
								<Pill tone={TONE.GUARDRAIL}>{humanCode(attempt.error_code)}</Pill>
							) : (
								<Pill tone={TONE.PASS}>{copy.ATTEMPT_OK}</Pill>
							)}
						</li>
					),
				)}
			</ol>
		</Panel>
	);
};
