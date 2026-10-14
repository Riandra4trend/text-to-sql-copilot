import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import table from "../../../components/table.module.css";
import { GUARDRAILS_MESSAGE } from "../../../messages/guardrails/message";
import { LOCALE } from "../../../shared/locale";
import type { TGuardrailPolicy, TGuardrailRole } from "../../../shared/types/catalog";

type TRoleTableProps = { policy: TGuardrailPolicy };

const ALL_ROWS = "all";
const SEPARATOR = ", ";

export const RoleTable: FC<TRoleTableProps> = (props): ReactElement => {
	const copy = useCopy(GUARDRAILS_MESSAGE);
	const { locale } = usePreferences();
	const list = (items: string[]): string => (A.isEmpty(items) ? copy.NONE : A.join(items, SEPARATOR));
	return (
		<Panel title={copy.ROLES} flush>
			<div className={table.wrap}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.ROLE}</th>
							<th scope="col">{copy.ROW_SCOPE}</th>
							<th scope="col">{copy.HIDDEN_COLUMNS}</th>
							<th scope="col">{copy.HIDDEN_MEASURES}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.policy.roles,
							(role: TGuardrailRole): ReactElement => (
								<tr key={role.name}>
									<td className={table.strong}>{locale === LOCALE.ID ? role.label_id : role.label_en}</td>
									<td>{role.row_scope === ALL_ROWS ? copy.SCOPE_ALL : copy.SCOPE_BRANCHES}</td>
									<td className={table.mono}>{list(role.hidden_columns)}</td>
									<td>{list(role.hidden_measures)}</td>
								</tr>
							),
						)}
					</tbody>
				</table>
			</div>
		</Panel>
	);
};
