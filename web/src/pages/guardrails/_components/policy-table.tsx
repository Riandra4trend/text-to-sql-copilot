import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import table from "../../../components/table.module.css";
import { GUARDRAILS_MESSAGE } from "../../../messages/guardrails/message";
import type { TGuardrailPolicy } from "../../../shared/types/catalog";
import styles from "./guardrails.module.css";

type TPolicyTableProps = { policy: TGuardrailPolicy };
type TRowPolicy = TGuardrailPolicy["row_policies"][number];

export const PolicyTable: FC<TPolicyTableProps> = (props): ReactElement => {
	const copy = useCopy(GUARDRAILS_MESSAGE);
	return (
		<Panel title={copy.POLICIES} flush>
			<p className={styles.intro}>{copy.POLICIES_BODY}</p>
			<div className={table.wrap}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.TABLE}</th>
							<th scope="col">{copy.RULE}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.policy.row_policies,
							(policy: TRowPolicy): ReactElement => (
								<tr key={policy.table}>
									<td className={table.mono}>{policy.table}</td>
									<td className={table.mono}>{policy.rule}</td>
								</tr>
							),
						)}
					</tbody>
				</table>
			</div>
		</Panel>
	);
};
