import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import table from "../../../components/table.module.css";
import { formatDate } from "../../../lib/format";
import { MODEL_MESSAGE } from "../../../messages/model/message";
import { LOCALE } from "../../../shared/locale";
import type { TPeriodInfo } from "../../../shared/types/semantic";

type TPeriodTableProps = { periods: TPeriodInfo[]; asOf: string };

const SEPARATOR = ", ";
const MAX_SYNONYMS = 3;

export const PeriodTable: FC<TPeriodTableProps> = (props): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	const { locale } = usePreferences();
	return (
		<Panel
			title={copy.PERIODS}
			actions={<span className={table.mono}>{`${copy.AS_OF}: ${formatDate(props.asOf, locale)}`}</span>}
			flush
		>
			<div className={table.wrap}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.PERIOD}</th>
							<th scope="col">{copy.RESOLVES_TO}</th>
							<th scope="col">{copy.SYNONYMS}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.periods,
							(period: TPeriodInfo): ReactElement => (
								<tr key={period.name}>
									<td className={table.strong}>{locale === LOCALE.ID ? period.label_id : period.label_en}</td>
									<td
										className={table.mono}
									>{`${formatDate(period.start, locale)} ${copy.RANGE_TO} ${formatDate(period.end, locale)}`}</td>
									<td className={table.muted}>{A.join(A.take(period.synonyms, MAX_SYNONYMS), SEPARATOR)}</td>
								</tr>
							),
						)}
					</tbody>
				</table>
			</div>
		</Panel>
	);
};
