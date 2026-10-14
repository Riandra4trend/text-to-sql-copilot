import { A, D } from "@mobily/ts-belt";
import { type FC, type ReactElement, useState } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { Pill } from "../../../components/pill";
import table from "../../../components/table.module.css";
import { TONE, type TTone } from "../../../components/tone";
import { EVALUATION_MESSAGE } from "../../../messages/evaluation/message";
import { OUTCOME, type TOutcome } from "../../../shared/domain";
import { MIDDLE_DOT } from "../../../shared/text";
import type { TCaseResult } from "../../../shared/types/catalog";
import styles from "./evaluation.module.css";

type TCaseTableProps = { cases: TCaseResult[] };
type TEvalCopy = Record<keyof (typeof EVALUATION_MESSAGE)["en"], string>;

const FILTER = { ALL: "all", MISSED: "missed", SCOPE: "scope" } as const;
type TFilter = (typeof FILTER)[keyof typeof FILTER];
const FILTERS: ReadonlyArray<TFilter> = [FILTER.ALL, FILTER.MISSED, FILTER.SCOPE];
const SCOPE_CATEGORY = "scope";
const OF = " / ";

const toneOf = (outcome: TOutcome): TTone =>
	match(outcome)
		.with(OUTCOME.CORRECT, OUTCOME.REFUSED_EXPECTED, (): TTone => TONE.PASS)
		.with(OUTCOME.NOT_COVERED, (): TTone => TONE.NEUTRAL)
		.with(OUTCOME.INCORRECT, OUTCOME.REFUSED_UNEXPECTED, OUTCOME.ERROR, (): TTone => TONE.ERROR)
		.exhaustive();

const text = (key: string, copy: TEvalCopy): string => D.get(copy, key as keyof TEvalCopy) ?? key;

const keep = (filter: TFilter, item: TCaseResult): boolean =>
	match(filter)
		.with(FILTER.ALL, (): boolean => true)
		.with(FILTER.MISSED, (): boolean => item.outcome !== OUTCOME.CORRECT)
		.with(FILTER.SCOPE, (): boolean => item.category === SCOPE_CATEGORY)
		.exhaustive();

export const CaseTable: FC<TCaseTableProps> = (props): ReactElement => {
	const copy = useCopy(EVALUATION_MESSAGE);
	const [filter, setFilter] = useState<TFilter>(FILTER.ALL);
	const filterLabel = (item: TFilter): string =>
		match(item)
			.with(FILTER.ALL, (): string => copy.FILTER_ALL)
			.with(FILTER.MISSED, (): string => copy.FILTER_MISSED)
			.with(FILTER.SCOPE, (): string => copy.FILTER_SCOPE)
			.exhaustive();
	const tabs = (
		<div className={styles.filters} role="tablist" aria-label={copy.QUESTIONS}>
			{A.map(
				FILTERS,
				(item: TFilter): ReactElement => (
					<button
						key={item}
						type="button"
						role="tab"
						aria-selected={item === filter}
						className={item === filter ? `${styles.filter} ${styles.active}` : styles.filter}
						onClick={(): void => setFilter(item)}
					>
						{filterLabel(item)}
					</button>
				),
			)}
		</div>
	);
	return (
		<Panel title={copy.QUESTIONS} actions={tabs} flush>
			<div className={styles.scroll}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.QUESTION}</th>
							<th scope="col">{copy.CATEGORY}</th>
							<th scope="col">{copy.OUTCOME}</th>
							<th scope="col" className={table.numeric}>
								{copy.ROWS}
							</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							A.filter(props.cases, (item: TCaseResult): boolean => keep(filter, item)),
							(item: TCaseResult): ReactElement => (
								<tr key={item.id}>
									<td>
										<div>{item.question}</div>
										<div className={table.mono}>{`${item.id}${MIDDLE_DOT}${item.persona}`}</div>
									</td>
									<td className={table.muted}>{text(item.category, copy)}</td>
									<td>
										<Pill tone={toneOf(item.outcome)}>{text(item.outcome, copy)}</Pill>
									</td>
									<td className={table.numeric}>{`${item.gold_rows}${OF}${item.candidate_rows}`}</td>
								</tr>
							),
						)}
					</tbody>
				</table>
			</div>
		</Panel>
	);
};
