import type { FC, ReactElement, ReactNode } from "react";
import type { TTone } from "./tone";
import styles from "./ui.module.css";

type TPillProps = { tone: TTone; children: ReactNode; title?: string };

export const Pill: FC<TPillProps> = (props): ReactElement => (
	<span className={`${styles.pill} ${styles[props.tone]}`} title={props.title}>
		{props.children}
	</span>
);
