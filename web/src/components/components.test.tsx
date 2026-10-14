import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ANSWER_MESSAGE } from "../messages/answer/message";
import { ERROR_MESSAGE } from "../messages/errors/message";
import { SQL_MESSAGE } from "../messages/sql/message";
import { AnswerLayout } from "../pages/workspace/_components/answer-layout";
import { FailureCard } from "../pages/workspace/_components/failure-card";
import { QuestionBar } from "../pages/workspace/_components/question-bar";
import type { TWorkspace } from "../pages/workspace/_hooks/use-workspace";
import { VIEW } from "../shared/view";
import { ANSWER, REFUSAL, SCOPED_SQL } from "../test/fixtures";
import { renderWithProviders } from "../test/render";
import { CheckResult } from "./check-result";
import { SqlView } from "./sql-view";

const WORKSPACE: TWorkspace = {
	question: ANSWER.question,
	setQuestion: (): void => undefined,
	ask: (): void => undefined,
	result: { view: VIEW.READY, answer: ANSWER },
	draft: ANSWER.original_sql,
	setDraft: (): void => undefined,
	run: (): void => undefined,
	check: (): void => undefined,
	checkState: { view: VIEW.IDLE },
	checking: false,
};

describe("SqlView", (): void => {
	it("marks the lines the guardrails injected", (): void => {
		const { container } = renderWithProviders(
			<SqlView
				sql={SCOPED_SQL}
				injected={["branch_id IN (9, 10, 11, 12)"]}
				label="sql"
				injectedLabel="added"
			/>,
		);
		expect(container.querySelectorAll("[title='added']")).toHaveLength(1);
	});
});

describe("FailureCard", (): void => {
	it("explains a refusal of model-written SQL step by step", (): void => {
		renderWithProviders(<FailureCard error={REFUSAL} />);
		expect(screen.getByRole("alert")).toHaveTextContent(ERROR_MESSAGE.en.sql_refused);
		expect(screen.getByText("customers.credit_limit")).toBeInTheDocument();
		expect(screen.getByText(ERROR_MESSAGE.en.PATH_TITLE)).toBeInTheDocument();
		expect(screen.getByText("Scripted demo model")).toBeInTheDocument();
		expect(screen.getByText(/req-0001/)).toBeInTheDocument();
	});

	it("speaks Indonesian when the interface does", (): void => {
		renderWithProviders(<FailureCard error={REFUSAL} />, "id");
		expect(screen.getByRole("alert")).toHaveTextContent(ERROR_MESSAGE.id.sql_refused);
	});
});

describe("CheckResult", (): void => {
	it("shows the rewritten statement when a check passes", (): void => {
		renderWithProviders(
			<CheckResult
				state={{
					view: VIEW.READY,
					result: {
						sql: SCOPED_SQL,
						original_sql: "",
						notices: [],
						injected: ["LIMIT 500"],
						tables: [],
						columns: [],
						cost: { peak_rows: 12, budget: 5000000 },
					},
				}}
			/>,
		);
		expect(screen.getByText(SQL_MESSAGE.en.CHECK_PASSED)).toBeInTheDocument();
	});
});

describe("QuestionBar", (): void => {
	it("asks the example that was clicked", (): void => {
		const onAsk = vi.fn();
		renderWithProviders(
			<QuestionBar
				question=""
				onChange={(): void => undefined}
				onAsk={onAsk}
				examples={[{ question: "5 produk terlaris bulan lalu", kind: "planner" }]}
				busy={false}
				compact={false}
			/>,
		);
		fireEvent.click(screen.getByText("5 produk terlaris bulan lalu"));
		expect(onAsk).toHaveBeenCalledWith("5 produk terlaris bulan lalu");
	});
});

describe("AnswerLayout", (): void => {
	it("shows the headline, provenance, scope, lineage and guardrail notices", (): void => {
		renderWithProviders(<AnswerLayout answer={ANSWER} workspace={WORKSPACE} />);
		expect(screen.getByText(ANSWER.headline ?? "")).toBeInTheDocument();
		expect(screen.getByText(ANSWER_MESSAGE.en.PROVENANCE_PLANNER)).toBeInTheDocument();
		expect(screen.getByText(`${ANSWER_MESSAGE.en.SCOPE}: ${ANSWER.scope}`)).toBeInTheDocument();
		expect(screen.getByText("gross_sales - returns_amount")).toBeInTheDocument();
		expect(screen.getByText(ANSWER_MESSAGE.en.NOTICE_ROW_SCOPE)).toBeInTheDocument();
		expect(screen.getAllByText("Rp 2,573,005,938").length).toBeGreaterThan(0);
	});
});
