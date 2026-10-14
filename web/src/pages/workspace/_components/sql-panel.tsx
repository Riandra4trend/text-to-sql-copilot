import { A } from "@mobily/ts-belt";
import { type FC, type ReactElement, useState } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { CheckResult } from "../../../components/check-result";
import { Panel } from "../../../components/panel";
import { SqlEditor } from "../../../components/sql-editor";
import { SqlView } from "../../../components/sql-view";
import type { TCheck } from "../../../lib/check-state";
import { SQL_MESSAGE } from "../../../messages/sql/message";
import styles from "./sql-panel.module.css";

type TSqlPanelProps = {
	executed: string | null;
	written: string | null;
	injected: string[];
	draft: string;
	onDraft: (value: string) => void;
	onRun: () => void;
	onCheck: () => void;
	checkState: TCheck;
	checking: boolean;
	busy: boolean;
};

const TAB = { EXECUTED: "executed", WRITTEN: "written", EDIT: "edit" } as const;
type TTab = (typeof TAB)[keyof typeof TAB];
const EDITOR_ID = "sql-editor";

export const SqlPanel: FC<TSqlPanelProps> = (props): ReactElement => {
	const copy = useCopy(SQL_MESSAGE);
	const tabs: TTab[] = props.executed ? [TAB.EXECUTED, TAB.WRITTEN, TAB.EDIT] : [TAB.WRITTEN, TAB.EDIT];
	const [chosen, setChosen] = useState<TTab>(tabs[0] ?? TAB.EDIT);
	const tab = A.includes(tabs, chosen) ? chosen : (tabs[0] ?? TAB.EDIT);
	const label = (item: TTab): string =>
		match(item)
			.with(TAB.EXECUTED, (): string => copy.EXECUTED)
			.with(TAB.WRITTEN, (): string => copy.WRITTEN)
			.with(TAB.EDIT, (): string => copy.EDIT)
			.exhaustive();
	const tabBar = (
		<div className={styles.tabs} role="tablist" aria-label={copy.TITLE}>
			{A.map(
				tabs,
				(item: TTab): ReactElement => (
					<button
						key={item}
						type="button"
						role="tab"
						aria-selected={item === tab}
						className={item === tab ? `${styles.tab} ${styles.current}` : styles.tab}
						onClick={(): void => setChosen(item)}
					>
						{label(item)}
					</button>
				),
			)}
		</div>
	);
	return (
		<Panel title={copy.TITLE} actions={tabBar} flush>
			{match(tab)
				.with(
					TAB.EXECUTED,
					(): ReactElement => (
						<>
							<SqlView
								sql={props.executed ?? ""}
								injected={props.injected}
								label={copy.EXECUTED}
								injectedLabel={copy.INJECTED}
							/>
							{A.isEmpty(props.injected) ? null : <p className={styles.legend}>{copy.INJECTED}</p>}
						</>
					),
				)
				.with(
					TAB.WRITTEN,
					(): ReactElement =>
						props.written ? (
							<SqlView sql={props.written} label={copy.WRITTEN} />
						) : (
							<p className={styles.empty}>{copy.EMPTY}</p>
						),
				)
				.with(
					TAB.EDIT,
					(): ReactElement => (
						<div className={styles.edit}>
							<SqlEditor
								id={EDITOR_ID}
								value={props.draft}
								onChange={props.onDraft}
								label={copy.EDITOR_LABEL}
							/>
							<div className={styles.actions}>
								<button
									type="button"
									className={styles.secondary}
									onClick={props.onCheck}
									disabled={props.checking}
								>
									{props.checking ? copy.CHECKING : copy.CHECK}
								</button>
								<button type="button" className={styles.run} onClick={props.onRun} disabled={props.busy}>
									{props.busy ? copy.RUNNING : copy.RUN}
								</button>
							</div>
							<CheckResult state={props.checkState} />
						</div>
					),
				)
				.exhaustive()}
		</Panel>
	);
};
