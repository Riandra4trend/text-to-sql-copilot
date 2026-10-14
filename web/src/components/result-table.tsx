import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { formatCell } from "../lib/format";
import { COLUMN_KIND } from "../shared/domain";
import type { TLocale } from "../shared/locale";
import type { TAnswerColumn, TCell } from "../shared/types/answer";
import styles from "./result-table.module.css";

type TResultTableProps = { columns: TAnswerColumn[]; rows: TCell[][]; locale: TLocale; caption: string };

export const ResultTable: FC<TResultTableProps> = (props): ReactElement => (
	<div className={styles.scroll}>
		<table className={styles.table}>
			<caption className="visually-hidden">{props.caption}</caption>
			<thead>
				<tr>
					{A.map(
						props.columns,
						(column: TAnswerColumn): ReactElement => (
							<th
								key={column.name}
								scope="col"
								className={column.kind === COLUMN_KIND.NUMBER ? styles.numeric : undefined}
							>
								{column.label}
							</th>
						),
					)}
				</tr>
			</thead>
			<tbody>
				{A.mapWithIndex(
					props.rows,
					(rowIndex: number, row: TCell[]): ReactElement => (
						<tr key={rowIndex}>
							{A.mapWithIndex(
								props.columns,
								(index: number, column: TAnswerColumn): ReactElement => (
									<td
										key={column.name}
										className={column.kind === COLUMN_KIND.NUMBER ? styles.numeric : undefined}
									>
										{formatCell(
											{ value: row[index], kind: column.kind, format: column.format, name: column.name },
											props.locale,
										)}
									</td>
								),
							)}
						</tr>
					),
				)}
			</tbody>
		</table>
	</div>
);
