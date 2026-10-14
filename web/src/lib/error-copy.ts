import { D } from "@mobily/ts-belt";
import type { ERROR_MESSAGE } from "../messages/errors/message";
import { ERROR_CODE } from "../shared/domain";

export type TErrorCopy = Record<keyof (typeof ERROR_MESSAGE)["en"], string>;

const LINE_TOKEN = "{line}";
const COLUMN_TOKEN = "{column}";
const UNDERSCORE = /_/g;
const SPACE = " ";

export const humanCode = (code: string): string => code.replace(UNDERSCORE, SPACE);

export const errorTitle = (code: string, copy: TErrorCopy): string =>
	D.get(copy, code as keyof TErrorCopy) ?? copy[ERROR_CODE.INTERNAL_ERROR];

export const positionText = (copy: TErrorCopy, line: number, column: number): string =>
	copy.SYNTAX_POSITION.replace(LINE_TOKEN, String(line)).replace(COLUMN_TOKEN, String(column));
