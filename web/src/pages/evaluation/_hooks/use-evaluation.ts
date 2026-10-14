import { useQuery } from "@tanstack/react-query";
import { match, P } from "ts-pattern";
import { apiGet, isApiError } from "../../../lib/api-client";
import { type EApiError, networkError } from "../../../lib/api-error";
import { API_PATH, QUERY_KEY } from "../../../shared/api";
import type { TEvalReport } from "../../../shared/types/catalog";
import { VIEW } from "../../../shared/view";

export type TEvaluationState =
	| { view: typeof VIEW.LOADING }
	| { view: typeof VIEW.ERROR; error: EApiError; retry: () => void }
	| { view: typeof VIEW.READY; report: TEvalReport };

export const useEvaluation = (): TEvaluationState => {
	const report = useQuery({
		queryKey: [QUERY_KEY.EVALUATION],
		queryFn: (): Promise<TEvalReport> => apiGet(API_PATH.EVALUATION),
	});
	return match({ error: report.error, data: report.data })
		.with(
			{ error: P.nonNullable },
			(found): TEvaluationState => ({
				view: VIEW.ERROR,
				error: isApiError(found.error) ? found.error : networkError(),
				retry: (): void => {
					void report.refetch();
				},
			}),
		)
		.with({ data: P.nonNullable }, (found): TEvaluationState => ({ view: VIEW.READY, report: found.data }))
		.otherwise((): TEvaluationState => ({ view: VIEW.LOADING }));
};
