import type { FC, ReactElement } from "react";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { KpiTile } from "../../../components/kpi-tile";
import { formatNumber } from "../../../lib/format";
import { GUARDRAILS_MESSAGE } from "../../../messages/guardrails/message";
import type { TGuardrailPolicy } from "../../../shared/types/catalog";
import styles from "./guardrails.module.css";

type TLimitTilesProps = { policy: TGuardrailPolicy };

export const LimitTiles: FC<TLimitTilesProps> = (props): ReactElement => {
	const copy = useCopy(GUARDRAILS_MESSAGE);
	const { locale } = usePreferences();
	const limits = props.policy.limits;
	return (
		<div className={styles.tiles}>
			<KpiTile label={copy.MAX_ROWS} value={formatNumber(limits.max_rows, locale)} />
			<KpiTile
				label={copy.BUDGET}
				value={formatNumber(limits.max_estimated_rows, locale)}
				note={copy.BUDGET_UNIT}
			/>
			<KpiTile
				label={copy.TIMEOUT}
				value={`${formatNumber(limits.timeout_seconds, locale)} ${copy.SECONDS}`}
			/>
			<KpiTile label={copy.RETRIES} value={formatNumber(limits.max_retries, locale)} />
			<KpiTile label={copy.FUNCTIONS} value={formatNumber(props.policy.allowed_function_count, locale)} />
		</div>
	);
};
