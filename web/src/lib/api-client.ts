import { API_PATH, HTTP_HEADER, HTTP_METHOD, JSON_CONTENT } from "../shared/api";
import type { TLocale } from "../shared/locale";
import { EApiError, networkError, toApiError } from "./api-error";
import { LOG_EVENT, logger } from "./logger";

type TRequest = { path: string; persona?: string; body?: unknown };

const send = async <T>(method: string, request: TRequest): Promise<T> => {
	const headers: Record<string, string> = { [HTTP_HEADER.ACCEPT]: JSON_CONTENT };
	if (request.persona) {
		headers[HTTP_HEADER.PERSONA] = request.persona;
	}
	if (request.body !== undefined) {
		headers[HTTP_HEADER.CONTENT_TYPE] = JSON_CONTENT;
	}
	let response: Response;
	try {
		response = await fetch(request.path, {
			method,
			headers,
			body: request.body === undefined ? undefined : JSON.stringify(request.body),
		});
	} catch {
		logger.warn(LOG_EVENT.API_FAILED, { path: request.path, status: 0 });
		throw networkError();
	}
	const body: unknown = await response.json().catch((): unknown => null);
	if (!response.ok) {
		const error = toApiError(response.status, body, response.headers.get(HTTP_HEADER.REQUEST_ID));
		logger.warn(LOG_EVENT.API_FAILED, { path: request.path, status: response.status, code: error.code });
		throw error;
	}
	return body as T;
};

export const apiGet = <T>(path: string, persona?: string): Promise<T> =>
	send<T>(HTTP_METHOD.GET, { path, persona });

export const apiPost = <T>(path: string, body: unknown, persona?: string): Promise<T> =>
	send<T>(HTTP_METHOD.POST, { path, body, persona });

export const askQuestion = <T>(question: string, persona: string): Promise<T> =>
	apiPost<T>(API_PATH.ASK, { question }, persona);

export const runSql = <T>(sql: string, persona: string, language: TLocale): Promise<T> =>
	apiPost<T>(API_PATH.SQL_RUN, { sql, language }, persona);

export const checkSql = <T>(sql: string, persona: string): Promise<T> =>
	apiPost<T>(API_PATH.SQL_CHECK, { sql }, persona);

export const isApiError = (error: unknown): error is EApiError => error instanceof EApiError;
