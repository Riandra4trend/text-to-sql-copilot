import type { FC, ReactElement, ReactNode } from "react";
import styles from "./ui.module.css";

type TPageHeaderProps = { title: string; subtitle?: string; aside?: ReactNode };

export const PageHeader: FC<TPageHeaderProps> = (props): ReactElement => (
	<header className={styles.pageHeader}>
		<div>
			<h1 className={styles.pageTitle}>{props.title}</h1>
			{props.subtitle ? <p className={styles.pageSubtitle}>{props.subtitle}</p> : null}
		</div>
		{props.aside}
	</header>
);
