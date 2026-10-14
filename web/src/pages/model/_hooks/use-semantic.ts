import { useQuery } from "@tanstack/react-query";
import { apiGet, isApiError } from "../../../lib/api-client";
import { type EApiError, networkError } from "../../../lib/api-error";
import { API_PATH, QUERY_KEY } from "../../../shared/api";
import type { TErd, TSemantic } from "../../../shared/types/semantic";
import { VIEW } from "../../../shared/view";

export type TSemanticState =
	| { view: typeof VIEW.LOADING }
	| { view: typeof VIEW.ERROR; error: EApiError; retry: () => void }
	| { view: typeof VIEW.READY; semantic: TSemantic; erd: TErd };

export const useSemantic = (): TSemanticState => {
	const semantic = useQuery({
		queryKey: [QUERY_KEY.SEMANTIC],
		queryFn: (): Promise<TSemantic> => apiGet(API_PATH.SEMANTIC),
	});
	const erd = useQuery({ queryKey: [QUERY_KEY.ERD], queryFn: (): Promise<TErd> => apiGet(API_PATH.ERD) });
	const failure = semantic.error ?? erd.error;
	if (failure) {
		return {
			view: VIEW.ERROR,
			error: isApiError(failure) ? failure : networkError(),
			retry: (): void => {
				void semantic.refetch();
				void erd.refetch();
			},
		};
	}
	if (semantic.data && erd.data) {
		return { view: VIEW.READY, semantic: semantic.data, erd: erd.data };
	}
	return { view: VIEW.LOADING };
};
