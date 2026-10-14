import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { TagList } from "../../../components/tag-list";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import type { TLineage, TLineageMeasure } from "../../../shared/types/answer";
import styles from "./answer.module.css";

type TLineagePanelProps = { lineage: TLineage };

export const LineagePanel: FC<TLineagePanelProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	return (
		<Panel title={copy.LINEAGE}>
			<div className={styles.list}>
				{A.isEmpty(props.lineage.measures) ? <p className={styles.muted}>{copy.NO_MEASURES}</p> : null}
				{A.map(
					props.lineage.measures,
					(measure: TLineageMeasure): ReactElement => (
						<div key={measure.name} className={styles.lineage}>
							<div className={styles.lineageHead}>
								<strong>{measure.label}</strong>
								<span className={styles.muted}>{`${copy.OWNER}: ${measure.owner}`}</span>
							</div>
							<span className={styles.muted}>{measure.definition}</span>
							<code className={styles.mono}>{measure.formula}</code>
						</div>
					),
				)}
				<TagList label={copy.TABLES} items={props.lineage.tables} />
				<TagList label={copy.COLUMNS} items={props.lineage.columns} />
			</div>
		</Panel>
	);
};
