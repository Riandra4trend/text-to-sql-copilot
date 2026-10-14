import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { match, P } from "ts-pattern";
import { usePreferences } from "../../../app/_hooks/use-preferences";
import { apiGet, checkSql, isApiError } from "../../../lib/api-client";
import { type EApiError, networkError } from "../../../lib/api-error";
import type { TCheck } from "../../../lib/check-state";
import { API_PATH, QUERY_KEY } from "../../../shared/api";
import type { TCheckResult } from "../../../shared/types/answer";
import type { TGuardrailPolicy } from "../../../shared/types/catalog";
import { VIEW } from "../../../shared/view";

export type TPolicyState =
	| { view: typeof VIEW.LOADING }
	| { view: typeof VIEW.ERROR; error: EApiError; retry: () => void }
	| { view: typeof VIEW.READY; policy: TGuardrailPolicy };

export type TTryState = { selected: string | null; sql: string; result: TCheck; pending: boolean };
export type TGuardrails = {
	policy: TPolicyState;
	trial: TTryState;
	tryOut: (id: string, sql: string) => void;
};

const asError = (error: unknown): EApiError => (isApiError(error) ? error : networkError());

export const useGuardrails = (): TGuardrails => {
	const { persona } = usePreferences();
	const policy = useQuery({
		queryKey: [QUERY_KEY.GUARDRAILS],
		queryFn: (): Promise<TGuardrailPolicy> => apiGet(API_PATH.GUARDRAILS),
	});
	const [selected, setSelected] = useState<string | null>(null);
	const [sql, setSql] = useState<string>("");
	const [result, setResult] = useState<TCheck>({ view: VIEW.IDLE });
	const check = useMutation({
		mutationFn: (statement: string): Promise<TCheckResult> => checkSql<TCheckResult>(statement, persona),
		onSuccess: (checked: TCheckResult): void => setResult({ view: VIEW.READY, result: checked }),
		onError: (error: unknown): void => setResult({ view: VIEW.ERROR, error: asError(error) }),
	});
	const state = match({ error: policy.error, data: policy.data })
		.with(
			{ error: P.nonNullable },
			(found): TPolicyState => ({
				view: VIEW.ERROR,
				error: asError(found.error),
				retry: (): void => {
					void policy.refetch();
				},
			}),
		)
		.with({ data: P.nonNullable }, (found): TPolicyState => ({ view: VIEW.READY, policy: found.data }))
		.otherwise((): TPolicyState => ({ view: VIEW.LOADING }));
	return {
		policy: state,
		trial: { selected, sql, result, pending: check.isPending },
		tryOut: (id: string, statement: string): void => {
			setSelected(id);
			setSql(statement);
			check.mutate(statement);
		},
	};
};
