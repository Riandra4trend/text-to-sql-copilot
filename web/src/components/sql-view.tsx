import { A } from "@mobily/ts-belt";
import { type FC, type ReactElement, useMemo } from "react";
import { isInjectedLine, type TSqlLine, tokenizeSql, toLines } from "../lib/sql-highlight";
import styles from "./sql.module.css";
import { SqlTokens } from "./sql-tokens";

type TSqlViewProps = { sql: string; injected?: string[]; label: string; injectedLabel?: string };

export const SqlView: FC<TSqlViewProps> = (props): ReactElement => {
	const lines = useMemo((): TSqlLine[] => toLines(tokenizeSql(props.sql)), [props.sql]);
	const injected = props.injected ?? [];
	return (
		<figure className={styles.figure}>
			<figcaption className="visually-hidden">{props.label}</figcaption>
			<pre className={styles.view}>
				{A.mapWithIndex(lines, (index: number, line: TSqlLine): ReactElement => {
					const marked = isInjectedLine(line, injected);
					return (
						<span
							key={index}
							className={marked ? `${styles.line} ${styles.injected}` : styles.line}
							title={marked ? props.injectedLabel : undefined}
						>
							<span className={styles.gutter} aria-hidden="true">
								{index + 1}
							</span>
							<code className={styles.code}>
								<SqlTokens tokens={line.tokens} />
							</code>
						</span>
					);
				})}
			</pre>
		</figure>
	);
};
