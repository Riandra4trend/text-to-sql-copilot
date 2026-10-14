import { A } from "@mobily/ts-belt";
import { type FC, type ReactElement, useMemo } from "react";
import type { TErd, TErdRelation } from "../../../shared/types/semantic";
import { layout, rowY, type TBox, type TLayout } from "../_utils/erd-layout";
import styles from "./erd.module.css";
import { ErdEntityBox } from "./erd-entity";

type TErdDiagramProps = { erd: TErd; label: string };

const LOOP = 46;
const FOOT = 9;
const SPREAD = 6;
const ARROW = " → ";
const DOT = ".";

const edgePath = (source: TBox, target: TBox, relation: TErdRelation): string => {
	const y1 = rowY(source, relation.source_column);
	const y2 = rowY(target, relation.target_column);
	if (source.column === target.column) {
		const x = source.x + source.width;
		return `M ${x} ${y1} C ${x + LOOP} ${y1}, ${x + LOOP} ${y2}, ${x} ${y2}`;
	}
	const x1 = source.x + source.width;
	const x2 = target.x;
	const middle = (x1 + x2) / 2;
	return `M ${x1} ${y1} C ${middle} ${y1}, ${middle} ${y2}, ${x2} ${y2}`;
};

const crowFoot = (source: TBox, relation: TErdRelation): string => {
	const x = source.x + source.width;
	const y = rowY(source, relation.source_column);
	return `M ${x + FOOT} ${y} L ${x} ${y - SPREAD} M ${x + FOOT} ${y} L ${x} ${y} M ${x + FOOT} ${y} L ${x} ${y + SPREAD}`;
};

const oneBar = (source: TBox, target: TBox, relation: TErdRelation): string => {
	const y = rowY(target, relation.target_column);
	const x = source.column === target.column ? target.x + target.width + 5 : target.x - 5;
	return `M ${x} ${y - SPREAD} L ${x} ${y + SPREAD}`;
};

export const ErdDiagram: FC<TErdDiagramProps> = (props): ReactElement => {
	const placed = useMemo((): TLayout => layout(props.erd), [props.erd]);
	const byName = (name: string): TBox | undefined =>
		A.find(placed.boxes, (box: TBox): boolean => box.entity.name === name) ?? undefined;
	return (
		<div className={styles.scroll}>
			<svg
				className={styles.diagram}
				viewBox={`0 0 ${placed.width + LOOP} ${placed.height}`}
				role="img"
				aria-label={props.label}
				style={{ minWidth: placed.width }}
			>
				{A.mapWithIndex(props.erd.relations, (index: number, relation: TErdRelation): ReactElement | null => {
					const source = byName(relation.source);
					const target = byName(relation.target);
					if (!source || !target) {
						return null;
					}
					return (
						<g key={index} className={styles.edge}>
							<title>
								{`${relation.source}${DOT}${relation.source_column}${ARROW}${relation.target}${DOT}${relation.target_column}`}
							</title>
							<path d={edgePath(source, target, relation)} />
							<path d={crowFoot(source, relation)} />
							<path d={oneBar(source, target, relation)} />
						</g>
					);
				})}
				{A.map(
					placed.boxes,
					(box: TBox): ReactElement => (
						<ErdEntityBox key={box.entity.name} box={box} />
					),
				)}
			</svg>
		</div>
	);
};
