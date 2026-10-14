import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import styles from "./answer.module.css";

type TExplanationPanelProps = { sentences: string[] };

export const ExplanationPanel: FC<TExplanationPanelProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	return (
		<Panel title={copy.EXPLANATION}>
			<ol className={styles.sentences}>
				{A.mapWithIndex(
					props.sentences,
					(index: number, sentence: string): ReactElement => (
						<li key={index}>{sentence}</li>
					),
				)}
			</ol>
		</Panel>
	);
};
