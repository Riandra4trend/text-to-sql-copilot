import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import styles from "./ui.module.css";

type TLoadingProps = { label: string; lines?: number };

const SKELETON_WIDTHS = ["92%", "76%", "84%", "60%", "70%"] as const;
const DEFAULT_LINES = 3;

export const LoadingState: FC<TLoadingProps> = (props): ReactElement => (
	<div className={styles.state} role="status" aria-live="polite">
		<span className="visually-hidden">{props.label}</span>
		{A.map(
			A.take(SKELETON_WIDTHS, props.lines ?? DEFAULT_LINES),
			(width: string): ReactElement => (
				<div key={width} className={styles.skeleton} style={{ width }} />
			),
		)}
	</div>
);
