import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { humanCode } from "../lib/error-copy";
import type { TViolation } from "../lib/failure";
import styles from "./violation-list.module.css";

type TViolationListProps = { violations: TViolation[] };

export const ViolationList: FC<TViolationListProps> = (props): ReactElement | null =>
	A.isEmpty(props.violations) ? null : (
		<ul className={styles.violations}>
			{A.mapWithIndex(
				props.violations,
				(index: number, violation: TViolation): ReactElement => (
					<li key={`${violation.rule}-${index}`} className={styles.violation}>
						<span className={styles.rule}>{humanCode(violation.rule)}</span>
						<span>{violation.message}</span>
						{violation.subject ? <code className={styles.subject}>{violation.subject}</code> : null}
					</li>
				),
			)}
		</ul>
	);
