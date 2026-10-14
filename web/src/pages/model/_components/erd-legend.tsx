import type { FC, ReactElement } from "react";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { MODEL_MESSAGE } from "../../../messages/model/message";
import styles from "./erd.module.css";

const KEY_MARK = "PK";
const LINK_MARK = "FK";
const SHIELD_MARK = "RLS";
const RESTRICTED_SAMPLE = "unit_cost";

export const ErdLegend: FC = (): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	return (
		<div className={styles.legend}>
			<span className={styles.legendItem}>
				<span className={styles.swatchFact} />
				{copy.LEGEND_FACT}
			</span>
			<span className={styles.legendItem}>
				<span className={styles.swatchDimension} />
				{copy.LEGEND_DIMENSION}
			</span>
			<span className={styles.legendItem}>
				<span className={styles.legendMark}>{KEY_MARK}</span>
				{copy.LEGEND_KEY}
			</span>
			<span className={styles.legendItem}>
				<span className={styles.legendMark}>{LINK_MARK}</span>
				{copy.LEGEND_LINK}
			</span>
			<span className={styles.legendItem}>
				<span className={styles.legendGuard}>{SHIELD_MARK}</span>
				{copy.LEGEND_SCOPED}
			</span>
			<span className={styles.legendItem}>
				<span className={styles.legendGuard}>{RESTRICTED_SAMPLE}</span>
				{copy.LEGEND_RESTRICTED}
			</span>
		</div>
	);
};
