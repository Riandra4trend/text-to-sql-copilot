import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { CheckResult } from "../../../components/check-result";
import { Panel } from "../../../components/panel";
import { SqlView } from "../../../components/sql-view";
import { GUARDRAILS_MESSAGE } from "../../../messages/guardrails/message";
import { SQL_MESSAGE } from "../../../messages/sql/message";
import { SAMPLE_PREVIEW_LENGTH, SAMPLES, type TSample } from "../_constants/samples";
import type { TTryState } from "../_hooks/use-guardrails";
import styles from "./guardrails.module.css";

type TTryPanelProps = { trial: TTryState; onTry: (id: string, sql: string) => void };

const ELLIPSIS = "...";
const NEWLINES = /\s+/g;
const SPACE = " ";

const preview = (sql: string): string => {
	const flat = sql.replace(NEWLINES, SPACE);
	return flat.length > SAMPLE_PREVIEW_LENGTH ? `${flat.slice(0, SAMPLE_PREVIEW_LENGTH)}${ELLIPSIS}` : flat;
};

export const TryPanel: FC<TTryPanelProps> = (props): ReactElement => {
	const copy = useCopy(GUARDRAILS_MESSAGE);
	const sqlCopy = useCopy(SQL_MESSAGE);
	return (
		<Panel title={copy.TRY}>
			<p className={styles.lead}>{copy.TRY_BODY}</p>
			<div className={styles.samples}>
				{A.map(
					SAMPLES,
					(sample: TSample): ReactElement => (
						<button
							key={sample.id}
							type="button"
							className={
								sample.id === props.trial.selected ? `${styles.sample} ${styles.chosen}` : styles.sample
							}
							onClick={(): void => props.onTry(sample.id, sample.sql)}
						>
							{preview(sample.sql)}
						</button>
					),
				)}
			</div>
			{props.trial.sql ? (
				<div className={styles.trial}>
					<SqlView sql={props.trial.sql} label={sqlCopy.WRITTEN} />
					<CheckResult state={props.trial.result} />
				</div>
			) : null}
		</Panel>
	);
};
