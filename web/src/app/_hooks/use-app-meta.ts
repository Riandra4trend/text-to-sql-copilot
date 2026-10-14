import { useQuery } from "@tanstack/react-query";
import { apiGet } from "../../lib/api-client";
import { API_PATH, QUERY_KEY } from "../../shared/api";
import type { THealth, TPersona } from "../../shared/types/catalog";

export type TAppMeta = { health: THealth | undefined; personas: TPersona[] };

export const useAppMeta = (): TAppMeta => {
	const health = useQuery({
		queryKey: [QUERY_KEY.HEALTH],
		queryFn: (): Promise<THealth> => apiGet(API_PATH.HEALTH),
	});
	const personas = useQuery({
		queryKey: [QUERY_KEY.PERSONAS],
		queryFn: (): Promise<TPersona[]> => apiGet(API_PATH.PERSONAS),
	});
	return { health: health.data, personas: personas.data ?? [] };
};
