import type { FC, ReactElement, ReactNode } from "react";
import styles from "./ui.module.css";

type TPanelProps = {
	title?: string;
	actions?: ReactNode;
	children: ReactNode;
	flush?: boolean;
	label?: string;
};

export const Panel: FC<TPanelProps> = (props): ReactElement => (
	<section className={styles.panel} aria-label={props.label ?? props.title}>
		{props.title ? (
			<div className={styles.panelHead}>
				<h2 className={styles.panelTitle}>{props.title}</h2>
				{props.actions}
			</div>
		) : null}
		<div className={props.flush ? styles.flush : styles.panelBody}>{props.children}</div>
	</section>
);
