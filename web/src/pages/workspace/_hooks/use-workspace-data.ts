import { useQuery } from "@tanstack/react-query";
import { usePreferences } from "../../../app/_hooks/use-preferences";
import { apiGet } from "../../../lib/api-client";
import { API_PATH, QUERY_KEY } from "../../../shared/api";
import type { TExample, THistoryEntry } from "../../../shared/types/catalog";

export type TWorkspaceData = { examples: TExample[]; history: THistoryEntry[] };

export const useWorkspaceData = (): TWorkspaceData => {
	const { persona } = usePreferences();
	const examples = useQuery({
		queryKey: [QUERY_KEY.EXAMPLES],
		queryFn: (): Promise<TExample[]> => apiGet(API_PATH.EXAMPLES),
	});
	const history = useQuery({
		queryKey: [QUERY_KEY.HISTORY, persona],
		queryFn: (): Promise<THistoryEntry[]> => apiGet(API_PATH.HISTORY, persona),
	});
	return { examples: examples.data ?? [], history: history.data ?? [] };
};
