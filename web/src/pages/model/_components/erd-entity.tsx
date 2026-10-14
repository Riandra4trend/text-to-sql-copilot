import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match, P } from "ts-pattern";
import { useCopy, usePreferences } from "../../../app/_hooks/use-preferences";
import { MODEL_MESSAGE } from "../../../messages/model/message";
import { ENTITY_KIND } from "../../../shared/domain";
import { LOCALE } from "../../../shared/locale";
import type { TErdColumn } from "../../../shared/types/semantic";
import { HEADER, ROW, type TBox } from "../_utils/erd-layout";
import styles from "./erd.module.css";

type TErdEntityBoxProps = { box: TBox };

const TEXT_INSET = 10;
const NAME_INSET = 32;
const KEY_MARK = "PK";
const LINK_MARK = "FK";
const SHIELD_MARK = "RLS";
const EMPTY = "";
const OPEN_PAREN = "(";
const CORNER = 6;

const shortType = (type: string): string => type.split(OPEN_PAREN)[0] ?? type;

const lockPath = (x: number, y: number): string =>
	`M ${x} ${y - 1} h 8 v 6 h -8 z M ${x + 1.6} ${y - 1} v -2 a 2.4 2.4 0 0 1 4.8 0 v 2`;

const marker = (column: TErdColumn): string =>
	match(column)
		.with({ primary_key: true }, (): string => KEY_MARK)
		.with({ references: P.string }, (): string => LINK_MARK)
		.with({ references: P.nullish }, (): string => EMPTY)
		.exhaustive();

export const ErdEntityBox: FC<TErdEntityBoxProps> = (props): ReactElement => {
	const copy = useCopy(MODEL_MESSAGE);
	const { locale } = usePreferences();
	const box = props.box;
	const entity = box.entity;
	const isFact = entity.kind === ENTITY_KIND.FACT;
	const label = locale === LOCALE.ID ? entity.label_id : entity.label_en;
	return (
		<g className={styles.entity}>
			<title>{`${entity.name}: ${entity.description}`}</title>
			<rect className={styles.box} x={box.x} y={box.y} width={box.width} height={box.height} rx={CORNER} />
			<rect
				className={isFact ? styles.headFact : styles.headDimension}
				x={box.x}
				y={box.y}
				width={box.width}
				height={HEADER}
				rx={CORNER}
			/>
			<text className={styles.name} x={box.x + TEXT_INSET} y={box.y + 15}>
				{entity.name}
			</text>
			<text className={styles.caption} x={box.x + TEXT_INSET} y={box.y + 28}>
				{label}
			</text>
			{entity.row_policy ? (
				<text className={styles.shield} x={box.x + box.width - TEXT_INSET} y={box.y + 15} textAnchor="end">
					<title>{`${copy.LEGEND_SCOPED}: ${entity.row_policy}`}</title>
					{SHIELD_MARK}
				</text>
			) : null}
			{A.mapWithIndex(entity.columns, (index: number, column: TErdColumn): ReactElement => {
				const y = box.y + HEADER + index * ROW + ROW / 2;
				const restricted = column.visible_to !== null;
				return (
					<g key={column.name}>
						<title>{column.description}</title>
						{restricted ? (
							<path className={styles.lock} d={lockPath(box.x + TEXT_INSET + 2, y)} />
						) : (
							<text className={styles.mark} x={box.x + TEXT_INSET} y={y} dy="0.35em">
								{marker(column)}
							</text>
						)}
						<text
							className={restricted ? styles.restricted : styles.column}
							x={box.x + NAME_INSET}
							y={y}
							dy="0.35em"
						>
							{column.name}
						</text>
						<text
							className={styles.type}
							x={box.x + box.width - TEXT_INSET}
							y={y}
							dy="0.35em"
							textAnchor="end"
						>
							{shortType(column.type)}
						</text>
					</g>
				);
			})}
		</g>
	);
};
