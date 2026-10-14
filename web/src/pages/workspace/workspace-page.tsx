import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../app/_hooks/use-preferences";
import { LoadingState } from "../../components/loading-state";
import { PageHeader } from "../../components/page-header";
import { Panel } from "../../components/panel";
import { WORKSPACE_MESSAGE } from "../../messages/workspace/message";
import { VIEW } from "../../shared/view";
import { AnswerLayout } from "./_components/answer-layout";
import { FailureLayout } from "./_components/failure-layout";
import { QuestionBar } from "./_components/question-bar";
import { Welcome } from "./_components/welcome";
import { useWorkspace } from "./_hooks/use-workspace";
import { useWorkspaceData } from "./_hooks/use-workspace-data";

const LOADING_LINES = 5;

const WorkspacePage: FC = (): ReactElement => {
	const copy = useCopy(WORKSPACE_MESSAGE);
	const workspace = useWorkspace();
	const data = useWorkspaceData();
	return (
		<>
			<PageHeader title={copy.TITLE} subtitle={copy.SUBTITLE} />
			<QuestionBar
				question={workspace.question}
				onChange={workspace.setQuestion}
				onAsk={workspace.ask}
				examples={data.examples}
				busy={workspace.result.view === VIEW.LOADING}
				compact={workspace.result.view !== VIEW.IDLE}
			/>
			{match(workspace.result)
				.with(
					{ view: VIEW.IDLE },
					(): ReactElement => <Welcome history={data.history} onAsk={workspace.ask} />,
				)
				.with(
					{ view: VIEW.LOADING },
					(): ReactElement => (
						<Panel>
							<LoadingState label={copy.LOADING} lines={LOADING_LINES} />
						</Panel>
					),
				)
				.with(
					{ view: VIEW.READY },
					(state): ReactElement => <AnswerLayout answer={state.answer} workspace={workspace} />,
				)
				.with(
					{ view: VIEW.ERROR },
					(state): ReactElement => <FailureLayout error={state.error} workspace={workspace} />,
				)
				.exhaustive()}
		</>
	);
};

export default WorkspacePage;
