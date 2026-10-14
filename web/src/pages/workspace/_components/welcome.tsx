import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { WORKSPACE_MESSAGE } from "../../../messages/workspace/message";
import type { THistoryEntry } from "../../../shared/types/catalog";
import styles from "./answer.module.css";
import { RecentList } from "./recent-list";
import layout from "./workspace.module.css";

type TWelcomeProps = { history: THistoryEntry[]; onAsk: (question: string) => void };

export const Welcome: FC<TWelcomeProps> = (props): ReactElement => {
	const copy = useCopy(WORKSPACE_MESSAGE);
	const steps = [copy.STEP_1, copy.STEP_2, copy.STEP_3, copy.STEP_4];
	return (
		<div className={layout.grid}>
			<Panel title={copy.WELCOME_TITLE}>
				<p className={styles.muted}>{copy.WELCOME_BODY}</p>
				<ol className={styles.steps}>
					{A.map(
						steps,
						(step: string): ReactElement => (
							<li key={step} className={styles.step}>
								{step}
							</li>
						),
					)}
				</ol>
			</Panel>
			<RecentList history={props.history} onAsk={props.onAsk} />
		</div>
	);
};
