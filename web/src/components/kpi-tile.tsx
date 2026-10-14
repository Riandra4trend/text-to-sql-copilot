import type { FC, ReactElement } from "react";
import styles from "./ui.module.css";

type TKpiTileProps = { label: string; value: string; note?: string };

export const KpiTile: FC<TKpiTileProps> = (props): ReactElement => (
	<div className={styles.kpi}>
		<span className={styles.kpiLabel}>{props.label}</span>
		<span className={styles.kpiValue}>{props.value}</span>
		{props.note ? <span className={styles.kpiNote}>{props.note}</span> : null}
	</div>
);
