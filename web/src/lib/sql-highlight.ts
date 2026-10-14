import { A } from "@mobily/ts-belt";
import { match, P } from "ts-pattern";

export const SQL_TOKEN = {
	KEYWORD: "keyword",
	FUNCTION: "function",
	STRING: "string",
	NUMBER: "number",
	COMMENT: "comment",
	IDENTIFIER: "identifier",
	PUNCTUATION: "punctuation",
	SPACE: "space",
} as const;
export type TSqlTokenKind = (typeof SQL_TOKEN)[keyof typeof SQL_TOKEN];
export type TSqlToken = { kind: TSqlTokenKind; text: string };
export type TSqlLine = { tokens: TSqlToken[]; text: string };

const KEYWORDS = new Set([
	"SELECT",
	"FROM",
	"WHERE",
	"AND",
	"OR",
	"NOT",
	"IN",
	"IS",
	"NULL",
	"AS",
	"ON",
	"JOIN",
	"LEFT",
	"RIGHT",
	"FULL",
	"OUTER",
	"INNER",
	"CROSS",
	"GROUP",
	"BY",
	"ORDER",
	"HAVING",
	"LIMIT",
	"OFFSET",
	"WITH",
	"UNION",
	"ALL",
	"DISTINCT",
	"CASE",
	"WHEN",
	"THEN",
	"ELSE",
	"END",
	"BETWEEN",
	"LIKE",
	"DESC",
	"ASC",
	"NULLS",
	"LAST",
	"FIRST",
	"OVER",
	"PARTITION",
	"USING",
	"EXISTS",
	"DATE",
	"TRUE",
	"FALSE",
	"INTERVAL",
	"DELETE",
	"DROP",
	"INSERT",
	"UPDATE",
	"INTO",
	"VALUES",
	"SET",
	"TABLE",
	"CREATE",
	"ALTER",
	"PRAGMA",
	"ATTACH",
	"COPY",
	"FILTER",
	"NATURAL",
]);
const PATTERN =
	/(--[^\n]*)|('(?:[^']|'')*'?)|("(?:[^"]|"")*"?)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)/g;
const GROUP_COUNT = 6;
const WORD_GROUP = 4;
const OPEN_PAREN = "(";
const NEWLINE = "\n";
const EMPTY = "";

const wordKind = (word: string, rest: string): TSqlTokenKind => {
	if (KEYWORDS.has(word.toUpperCase())) {
		return SQL_TOKEN.KEYWORD;
	}
	return rest.trimStart().startsWith(OPEN_PAREN) ? SQL_TOKEN.FUNCTION : SQL_TOKEN.IDENTIFIER;
};

const kindOf = (groups: ReadonlyArray<string | undefined>, rest: string): TSqlTokenKind =>
	match(A.getIndexBy(groups, (group: string | undefined): boolean => group !== undefined) ?? -1)
		.with(0, (): TSqlTokenKind => SQL_TOKEN.COMMENT)
		.with(1, (): TSqlTokenKind => SQL_TOKEN.STRING)
		.with(2, (): TSqlTokenKind => SQL_TOKEN.IDENTIFIER)
		.with(3, (): TSqlTokenKind => SQL_TOKEN.NUMBER)
		.with(WORD_GROUP, (): TSqlTokenKind => wordKind(groups[WORD_GROUP] ?? EMPTY, rest))
		.with(GROUP_COUNT - 1, (): TSqlTokenKind => SQL_TOKEN.SPACE)
		.with(P.number, (): TSqlTokenKind => SQL_TOKEN.PUNCTUATION)
		.exhaustive();

export const tokenizeSql = (sql: string): TSqlToken[] =>
	A.map(Array.from(sql.matchAll(PATTERN)), (found: RegExpExecArray): TSqlToken => {
		const end = found.index + found[0].length;
		return { kind: kindOf(A.slice(found, 1, GROUP_COUNT), sql.slice(end)), text: found[0] };
	}) as TSqlToken[];

const emptyLine = (): TSqlLine => ({ tokens: [], text: EMPTY });

const appendPart = (lines: TSqlLine[], token: TSqlToken, part: string, startsLine: boolean): TSqlLine[] => {
	const next = startsLine ? [...lines, emptyLine()] : lines;
	const last = next[next.length - 1] ?? emptyLine();
	const pieces = part === EMPTY ? [] : [{ kind: token.kind, text: part }];
	return [...A.initOrEmpty(next), { tokens: [...last.tokens, ...pieces], text: last.text + part }];
};

export const toLines = (tokens: ReadonlyArray<TSqlToken>): TSqlLine[] =>
	A.reduce(tokens, [emptyLine()], (lines: TSqlLine[], token: TSqlToken): TSqlLine[] =>
		A.reduceWithIndex(
			token.text.split(NEWLINE),
			lines,
			(acc: TSqlLine[], part: string, index: number): TSqlLine[] => appendPart(acc, token, part, index > 0),
		),
	);

export const isInjectedLine = (line: TSqlLine, injected: ReadonlyArray<string>): boolean =>
	A.some(injected, (fragment: string): boolean => fragment !== EMPTY && line.text.includes(fragment));
