import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { match } from "ts-pattern";
import { usePreferences } from "../../../app/_hooks/use-preferences";
import { askQuestion, checkSql, isApiError, runSql } from "../../../lib/api-client";
import { type EApiError, networkError } from "../../../lib/api-error";
import type { TCheck } from "../../../lib/check-state";
import { failureSql } from "../../../lib/failure";
import { QUERY_KEY } from "../../../shared/api";
import type { TAnswer, TCheckResult } from "../../../shared/types/answer";
import { VIEW } from "../../../shared/view";

export const SEARCH_QUESTION = "q";
const REQUEST_KIND = { QUESTION: "question", SQL: "sql" } as const;
type TRequestKind = (typeof REQUEST_KIND)[keyof typeof REQUEST_KIND];
type TRequest = { kind: TRequestKind; text: string };

export type TResult =
	| { view: typeof VIEW.IDLE }
	| { view: typeof VIEW.LOADING }
	| { view: typeof VIEW.READY; answer: TAnswer }
	| { view: typeof VIEW.ERROR; error: EApiError };

export type TWorkspace = {
	question: string;
	setQuestion: (value: string) => void;
	ask: (question?: string) => void;
	result: TResult;
	draft: string;
	setDraft: (value: string) => void;
	run: () => void;
	check: () => void;
	checkState: TCheck;
	checking: boolean;
};

const asError = (error: unknown): EApiError => (isApiError(error) ? error : networkError());

export const useWorkspace = (): TWorkspace => {
	const { persona, locale } = usePreferences();
	const client = useQueryClient();
	const [params, setParams] = useSearchParams();
	const [question, setQuestion] = useState<string>(params.get(SEARCH_QUESTION) ?? "");
	const [result, setResult] = useState<TResult>({ view: VIEW.IDLE });
	const [draft, setDraft] = useState<string>("");
	const [checkState, setCheck] = useState<TCheck>({ view: VIEW.IDLE });
	const lastRequest = useRef<TRequest | null>(null);
	const startedFromUrl = useRef(false);
	const previousPersona = useRef(persona);

	const refreshHistory = (): void => {
		void client.invalidateQueries({ queryKey: [QUERY_KEY.HISTORY] });
	};
	const settle = (answer: TAnswer): void => {
		setResult({ view: VIEW.READY, answer });
		setDraft(answer.original_sql);
		refreshHistory();
	};
	const fail = (error: unknown): void => {
		const typed = asError(error);
		setResult({ view: VIEW.ERROR, error: typed });
		setDraft((current: string): string => failureSql(typed) ?? current);
		refreshHistory();
	};

	const askMutation = useMutation({
		mutationFn: (text: string): Promise<TAnswer> => askQuestion<TAnswer>(text, persona),
		onSuccess: settle,
		onError: fail,
	});
	const runMutation = useMutation({
		mutationFn: (sql: string): Promise<TAnswer> => runSql<TAnswer>(sql, persona, locale),
		onSuccess: settle,
		onError: fail,
	});
	const checkMutation = useMutation({
		mutationFn: (sql: string): Promise<TCheckResult> => checkSql<TCheckResult>(sql, persona),
		onSuccess: (checked: TCheckResult): void => setCheck({ view: VIEW.READY, result: checked }),
		onError: (error: unknown): void => setCheck({ view: VIEW.ERROR, error: asError(error) }),
	});

	const submit = (request: TRequest): void => {
		lastRequest.current = request;
		setCheck({ view: VIEW.IDLE });
		setResult({ view: VIEW.LOADING });
		match(request.kind)
			.with(REQUEST_KIND.QUESTION, (): void => askMutation.mutate(request.text))
			.with(REQUEST_KIND.SQL, (): void => runMutation.mutate(request.text))
			.exhaustive();
	};

	const ask = (text?: string): void => {
		const chosen = (text ?? question).trim();
		if (!chosen) {
			return;
		}
		setQuestion(chosen);
		setParams({ [SEARCH_QUESTION]: chosen }, { replace: true });
		submit({ kind: REQUEST_KIND.QUESTION, text: chosen });
	};

	const initial = params.get(SEARCH_QUESTION);
	useEffect((): void => {
		if (!startedFromUrl.current && initial) {
			startedFromUrl.current = true;
			submit({ kind: REQUEST_KIND.QUESTION, text: initial });
		}
	});

	useEffect((): void => {
		if (previousPersona.current !== persona) {
			previousPersona.current = persona;
			if (lastRequest.current) {
				submit(lastRequest.current);
			}
		}
	});

	return {
		question,
		setQuestion,
		ask,
		result,
		draft,
		setDraft,
		run: (): void => submit({ kind: REQUEST_KIND.SQL, text: draft }),
		check: (): void => checkMutation.mutate(draft),
		checkState,
		checking: checkMutation.isPending,
	};
};
