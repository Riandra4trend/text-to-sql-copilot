import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { Pill } from "../../../components/pill";
import { TONE } from "../../../components/tone";
import { WORKSPACE_MESSAGE } from "../../../messages/workspace/message";
import { ANSWERED } from "../../../shared/domain";
import type { THistoryEntry } from "../../../shared/types/catalog";
import styles from "./recent-list.module.css";

type TRecentListProps = { history: THistoryEntry[]; onAsk: (question: string) => void };

const MAX_RECENT = 8;

export const RecentList: FC<TRecentListProps> = (props): ReactElement => {
	const copy = useCopy(WORKSPACE_MESSAGE);
	return (
		<Panel title={copy.RECENT}>
			{A.isEmpty(props.history) ? (
				<p className={styles.empty}>{copy.RECENT_EMPTY}</p>
			) : (
				<ul className={styles.list}>
					{A.mapWithIndex(
						A.take(props.history, MAX_RECENT),
						(index: number, entry: THistoryEntry): ReactElement => (
							<li key={`${entry.at}-${index}`}>
								<button
									type="button"
									className={styles.item}
									onClick={(): void => props.onAsk(entry.question)}
								>
									<span className={styles.question}>{entry.question}</span>
									{entry.outcome === ANSWERED ? (
										<Pill tone={TONE.PASS}>{copy.RECENT_ANSWERED}</Pill>
									) : (
										<Pill tone={TONE.GUARDRAIL}>{copy.RECENT_REFUSED}</Pill>
									)}
								</button>
							</li>
						),
					)}
				</ul>
			)}
		</Panel>
	);
};
