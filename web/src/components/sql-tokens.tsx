import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import type { TSqlToken } from "../lib/sql-highlight";
import styles from "./sql.module.css";

type TSqlTokensProps = { tokens: TSqlToken[] };

export const SqlTokens: FC<TSqlTokensProps> = (props): ReactElement => (
	<>
		{A.mapWithIndex(
			props.tokens,
			(index: number, token: TSqlToken): ReactElement => (
				<span key={index} className={styles[token.kind]}>
					{token.text}
				</span>
			),
		)}
	</>
);
