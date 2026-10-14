import { A } from "@mobily/ts-belt";
import type { FC, FormEvent, KeyboardEvent, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { WORKSPACE_MESSAGE } from "../../../messages/workspace/message";
import { EXAMPLE_KIND, type TExampleKind } from "../../../shared/domain";
import type { TExample } from "../../../shared/types/catalog";
import styles from "./workspace.module.css";

type TQuestionBarProps = {
	question: string;
	onChange: (value: string) => void;
	onAsk: (question?: string) => void;
	examples: TExample[];
	busy: boolean;
	compact: boolean;
};

const QUESTION_FIELD = "question";
const SUBMIT_KEY = "Enter";

export const QuestionBar: FC<TQuestionBarProps> = (props): ReactElement => {
	const copy = useCopy(WORKSPACE_MESSAGE);
	const kindLabel = (kind: TExampleKind): string =>
		match(kind)
			.with(EXAMPLE_KIND.PLANNER, (): string => copy.EXAMPLE_PLANNER)
			.with(EXAMPLE_KIND.MODEL, (): string => copy.EXAMPLE_MODEL)
			.with(EXAMPLE_KIND.REFUSAL, (): string => copy.EXAMPLE_REFUSAL)
			.exhaustive();
	const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
		event.preventDefault();
		props.onAsk();
	};
	const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
		if (event.key === SUBMIT_KEY && !event.shiftKey) {
			event.preventDefault();
			props.onAsk();
		}
	};
	return (
		<form className={styles.ask} onSubmit={onSubmit}>
			<label className="visually-hidden" htmlFor={QUESTION_FIELD}>
				{copy.QUESTION_LABEL}
			</label>
			<div className={styles.askRow}>
				<textarea
					id={QUESTION_FIELD}
					className={styles.question}
					rows={1}
					value={props.question}
					placeholder={copy.QUESTION_PLACEHOLDER}
					onChange={(event): void => props.onChange(event.target.value)}
					onKeyDown={onKeyDown}
				/>
				<button type="submit" className={styles.primary} disabled={props.busy}>
					{props.busy ? copy.ASKING : copy.ASK}
				</button>
			</div>
			<div className={props.compact ? `${styles.examples} ${styles.compact}` : styles.examples}>
				<span className={styles.examplesLabel}>{copy.EXAMPLES}</span>
				{A.map(
					props.examples,
					(example: TExample): ReactElement => (
						<button
							key={example.question}
							type="button"
							className={styles.chip}
							onClick={(): void => props.onAsk(example.question)}
						>
							<span className={styles.chipKind}>{kindLabel(example.kind)}</span>
							{example.question}
						</button>
					),
				)}
			</div>
		</form>
	);
};
