import type { FC, ReactElement } from "react";
import type { EApiError } from "../../../lib/api-error";
import { failureAttempts, failureSql } from "../../../lib/failure";
import type { TWorkspace } from "../_hooks/use-workspace";
import { AttemptsPanel } from "./attempts-panel";
import { FailureCard } from "./failure-card";
import { SqlPanel } from "./sql-panel";
import layout from "./workspace.module.css";

type TFailureLayoutProps = { error: EApiError; workspace: TWorkspace };

export const FailureLayout: FC<TFailureLayoutProps> = (props): ReactElement => (
	<div className={layout.grid}>
		<div className={layout.column}>
			<FailureCard error={props.error} />
		</div>
		<div className={layout.column}>
			<SqlPanel
				executed={null}
				written={failureSql(props.error)}
				injected={[]}
				draft={props.workspace.draft}
				onDraft={props.workspace.setDraft}
				onRun={props.workspace.run}
				onCheck={props.workspace.check}
				checkState={props.workspace.checkState}
				checking={props.workspace.checking}
				busy={false}
			/>
			<AttemptsPanel attempts={failureAttempts(props.error)} />
		</div>
	</div>
);
