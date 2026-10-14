import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { Pill } from "../../../components/pill";
import table from "../../../components/table.module.css";
import { TONE } from "../../../components/tone";
import { humanCode } from "../../../lib/error-copy";
import { EVALUATION_MESSAGE } from "../../../messages/evaluation/message";
import type { TGuardrailResult } from "../../../shared/types/catalog";
import styles from "./evaluation.module.css";

type TGuardrailCaseTableProps = { cases: TGuardrailResult[] };

export const GuardrailCaseTable: FC<TGuardrailCaseTableProps> = (props): ReactElement => {
	const copy = useCopy(EVALUATION_MESSAGE);
	return (
		<Panel title={copy.GUARDRAILS} flush>
			<div className={styles.scroll}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.STATEMENT}</th>
							<th scope="col">{copy.EXPECTED}</th>
							<th scope="col">{copy.ACTUAL}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.cases,
							(item: TGuardrailResult): ReactElement => (
								<tr key={item.id}>
									<td className={table.mono}>{item.sql}</td>
									<td className={table.muted}>{humanCode(item.expect)}</td>
									<td>
										<Pill tone={item.passed ? TONE.PASS : TONE.ERROR}>
											{item.passed ? copy.PASSED : humanCode(item.actual)}
										</Pill>
									</td>
								</tr>
							),
						)}
					</tbody>
				</table>
			</div>
		</Panel>
	);
};
