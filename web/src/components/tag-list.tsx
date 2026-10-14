import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import styles from "./tag-list.module.css";

type TTagListProps = { label: string; items: string[] };

export const TagList: FC<TTagListProps> = (props): ReactElement => (
	<div>
		<p className={styles.label}>{props.label}</p>
		<div className={styles.tags}>
			{A.map(
				props.items,
				(item: string): ReactElement => (
					<span key={item} className={styles.tag}>
						{item}
					</span>
				),
			)}
		</div>
	</div>
);
