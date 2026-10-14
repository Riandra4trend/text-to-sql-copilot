import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../app/_hooks/use-preferences";
import { LoadingState } from "../../components/loading-state";
import { PageHeader } from "../../components/page-header";
import { Panel } from "../../components/panel";
import { StatePanel } from "../../components/states";
import { TONE } from "../../components/tone";
import { errorTitle } from "../../lib/error-copy";
import { APP_MESSAGE } from "../../messages/app/message";
import { ERROR_MESSAGE } from "../../messages/errors/message";
import { MODEL_MESSAGE } from "../../messages/model/message";
import { MIDDLE_DOT } from "../../shared/text";
import { VIEW } from "../../shared/view";
import { DimensionTable } from "./_components/dimension-table";
import { ErdDiagram } from "./_components/erd-diagram";
import { ErdLegend } from "./_components/erd-legend";
import { MeasureTable } from "./_components/measure-table";
import styles from "./_components/model.module.css";
import { PeriodTable } from "./_components/period-table";
import { useSemantic } from "./_hooks/use-semantic";

const ModelPage: FC = (): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	const app = useCopy(APP_MESSAGE);
	const errors = useCopy(ERROR_MESSAGE);
	const state = useSemantic();
	return (
		<>
			<PageHeader title={copy.TITLE} subtitle={copy.SUBTITLE} />
			{match(state)
				.with(
					{ view: VIEW.LOADING },
					(): ReactElement => (
						<Panel>
							<LoadingState label={app.LOADING} lines={5} />
						</Panel>
					),
				)
				.with(
					{ view: VIEW.ERROR },
					(failed): ReactElement => (
						<StatePanel
							tone={TONE.ERROR}
							title={errorTitle(failed.error.code, errors)}
							body={errors.GENERIC_BODY}
						>
							<button type="button" className={styles.retry} onClick={failed.retry}>
								{app.RETRY}
							</button>
						</StatePanel>
					),
				)
				.with(
					{ view: VIEW.READY },
					(ready): ReactElement => (
						<div className={styles.stack}>
							<p className={styles.counts}>
								{`${ready.erd.entities.length} ${copy.SUMMARY_ENTITIES}${MIDDLE_DOT}${ready.semantic.measures.length} ${copy.SUMMARY_MEASURES}${MIDDLE_DOT}${ready.semantic.dimensions.length} ${copy.SUMMARY_DIMENSIONS}`}
							</p>
							<Panel title={copy.ERD} flush>
								<ErdDiagram erd={ready.erd} label={copy.ERD_LABEL} />
								<ErdLegend />
							</Panel>
							<MeasureTable measures={ready.semantic.measures} />
							<div className={styles.pair}>
								<DimensionTable dimensions={ready.semantic.dimensions} />
								<PeriodTable periods={ready.semantic.periods} asOf={ready.semantic.as_of} />
							</div>
						</div>
					),
				)
				.exhaustive()}
		</>
	);
};

export default ModelPage;
