import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { useCopy } from "../../../app/_hooks/use-preferences";
import { Panel } from "../../../components/panel";
import { ANSWER_MESSAGE } from "../../../messages/answer/message";
import { NOTICE_CODE } from "../../../shared/domain";
import type { TNotice } from "../../../shared/types/answer";
import styles from "./answer.module.css";

type TNoticePanelProps = { notices: TNotice[] };
type TAnswerCopy = Record<keyof (typeof ANSWER_MESSAGE)["en"], string>;

const noticeLabel = (code: string, copy: TAnswerCopy): string =>
	match(code)
		.with(NOTICE_CODE.LIMIT_ADDED, (): string => copy.NOTICE_LIMIT_ADDED)
		.with(NOTICE_CODE.LIMIT_LOWERED, (): string => copy.NOTICE_LIMIT_LOWERED)
		.with(NOTICE_CODE.ROW_SCOPE, (): string => copy.NOTICE_ROW_SCOPE)
		.with(NOTICE_CODE.STAR_EXPANDED, (): string => copy.NOTICE_STAR)
		.with(NOTICE_CODE.COST_CHECKED, (): string => copy.NOTICE_COST)
		.otherwise((): string => code);

export const NoticePanel: FC<TNoticePanelProps> = (props): ReactElement => {
	const copy = useCopy(ANSWER_MESSAGE);
	return (
		<Panel title={copy.NOTICES}>
			{A.isEmpty(props.notices) ? (
				<p className={styles.muted}>{copy.NOTICES_NONE}</p>
			) : (
				<ul className={styles.list}>
					{A.map(
						props.notices,
						(notice: TNotice): ReactElement => (
							<li key={notice.code} className={styles.notice}>
								<span className={styles.noticeCode}>{noticeLabel(notice.code, copy)}</span>
								{notice.message}
							</li>
						),
					)}
				</ul>
			)}
		</Panel>
	);
};
