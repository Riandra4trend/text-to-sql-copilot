import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { Pill } from "../../../components/pill";
import table from "../../../components/table.module.css";
import { TONE } from "../../../components/tone";
import { MODEL_MESSAGE } from "../../../messages/model/message";
import { LOCALE } from "../../../shared/locale";
import type { TMeasureInfo } from "../../../shared/types/semantic";

type TMeasureTableProps = { measures: TMeasureInfo[] };

const MAX_SYNONYMS = 6;
const SEPARATOR = ", ";

export const MeasureTable: FC<TMeasureTableProps> = (props): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	const { locale } = usePreferences();
	const isIndonesian = locale === LOCALE.ID;
	return (
		<Panel title={copy.MEASURES} flush>
			<div className={table.wrap}>
				<table className={table.table}>
					<thead>
						<tr>
							<th scope="col">{copy.MEASURE}</th>
							<th scope="col">{copy.DEFINITION}</th>
							<th scope="col">{copy.FORMULA}</th>
							<th scope="col">{copy.OWNER}</th>
							<th scope="col">{copy.SYNONYMS}</th>
						</tr>
					</thead>
					<tbody>
						{A.map(
							props.measures,
							(measure: TMeasureInfo): ReactElement => (
								<tr key={measure.name}>
									<td>
										<div className={table.strong}>{isIndonesian ? measure.label_id : measure.label_en}</div>
										<div className={table.mono}>{measure.name}</div>
										{measure.visible_to ? (
											<Pill
												tone={TONE.GUARDRAIL}
											>{`${copy.ROLE_LIMITED} ${A.join(measure.visible_to, SEPARATOR)}`}</Pill>
										) : null}
									</td>
									<td className={table.muted}>
										{isIndonesian ? measure.definition_id : measure.definition_en}
									</td>
									<td className={table.mono}>{measure.formula}</td>
									<td>{measure.owner}</td>
									<td>
										<div className={table.chips}>
											{A.map(
												A.take(measure.synonyms, MAX_SYNONYMS),
												(synonym: string): ReactElement => (
													<span key={synonym} className={table.chip}>
														{synonym}
													</span>
												),
											)}
										</div>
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
