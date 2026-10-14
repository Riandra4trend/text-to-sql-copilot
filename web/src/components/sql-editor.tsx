import { type ChangeEvent, type FC, type ReactElement, type UIEvent, useMemo, useRef } from "react";
import { tokenizeSql } from "../lib/sql-highlight";
import styles from "./sql.module.css";
import { SqlTokens } from "./sql-tokens";

type TSqlEditorProps = { value: string; onChange: (value: string) => void; label: string; id: string };

const TRAILING_LINE = "\n ";

export const SqlEditor: FC<TSqlEditorProps> = (props): ReactElement => {
	const mirror = useRef<HTMLPreElement>(null);
	const tokens = useMemo(
		(): ReturnType<typeof tokenizeSql> => tokenizeSql(props.value + TRAILING_LINE),
		[props.value],
	);
	const onScroll = (event: UIEvent<HTMLTextAreaElement>): void => {
		if (mirror.current) {
			mirror.current.scrollTop = event.currentTarget.scrollTop;
			mirror.current.scrollLeft = event.currentTarget.scrollLeft;
		}
	};
	const onChange = (event: ChangeEvent<HTMLTextAreaElement>): void => props.onChange(event.target.value);
	return (
		<div className={styles.editor}>
			<pre ref={mirror} className={styles.mirror} aria-hidden="true">
				<code>
					<SqlTokens tokens={tokens} />
				</code>
			</pre>
			<textarea
				id={props.id}
				className={styles.input}
				value={props.value}
				onChange={onChange}
				onScroll={onScroll}
				aria-label={props.label}
				spellCheck={false}
				autoCapitalize="off"
				autoCorrect="off"
				wrap="off"
			/>
		</div>
	);
};
