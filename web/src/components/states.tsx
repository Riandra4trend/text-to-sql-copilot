import type { FC, ReactElement, ReactNode } from "react";
import { match } from "ts-pattern";
import { TONE, type TTone } from "./tone";
import styles from "./ui.module.css";

type TStatePanelProps = { tone: TTone; title: string; body?: string; children?: ReactNode };

const toneClass = (tone: TTone): string =>
	match(tone)
		.with(TONE.ERROR, (): string => `${styles.state} ${styles.stateError}`)
		.with(TONE.GUARDRAIL, (): string => `${styles.state} ${styles.stateGuardrail}`)
		.with(TONE.NEUTRAL, TONE.ACCENT, TONE.PASS, (): string => styles.state ?? "")
		.exhaustive();

export const StatePanel: FC<TStatePanelProps> = (props): ReactElement => (
	<div className={toneClass(props.tone)} role={props.tone === TONE.ERROR ? "alert" : "status"}>
		<p className={styles.stateTitle}>{props.title}</p>
		{props.body ? <p className={styles.stateBody}>{props.body}</p> : null}
		{props.children}
	</div>
);
