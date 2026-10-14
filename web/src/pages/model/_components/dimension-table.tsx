import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import table from "../../../components/table.module.css";
import { MODEL_MESSAGE } from "../../../messages/model/message";
import { LOCALE } from "../../../shared/locale";
import type { TDimensionInfo } from "../../../shared/types/semantic";

type TDimensionTableProps = { dimensions: TDimensionInfo[] };

const MAX_MEMBERS = 6;
const MAX_SYNONYMS = 4;
const MORE = "+";
const SEPARATOR = ", ";

export const DimensionTable: FC<TDimensionTableProps> = (props): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	const { locale } = usePreferences();
	return (
		<Panel title={copy.DIMENSIONS} flush>
			<div className={table.wrap}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.DIMENSION}</th>
							<th scope="col">{copy.COLUMN}</th>
							<th scope="col">{copy.MEMBERS}</th>
							<th scope="col">{copy.SYNONYMS}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.dimensions,
							(dimension: TDimensionInfo): ReactElement => (
								<tr key={dimension.name}>
									<td className={table.strong}>
										{locale === LOCALE.ID ? dimension.label_id : dimension.label_en}
									</td>
									<td className={table.mono}>{dimension.column}</td>
									<td>
										<div className={table.chips}>
											{A.map(
												A.take(dimension.members, MAX_MEMBERS),
												(member: string): ReactElement => (
													<span key={member} className={table.chip}>
														{member}
													</span>
												),
											)}
											{dimension.members.length > MAX_MEMBERS ? (
												<span
													className={table.chip}
												>{`${MORE}${dimension.members.length - MAX_MEMBERS}`}</span>
											) : null}
										</div>
									</td>
									<td className={table.muted}>
										{A.join(A.take(dimension.synonyms, MAX_SYNONYMS), SEPARATOR)}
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
