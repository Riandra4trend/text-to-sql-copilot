import { ERROR_CODE } from "../shared/domain";

export type TErrorEnvelope = {
	error: { code: string; message: string; details: unknown; request_id: string | null };
};

export class EApiError extends Error {
	readonly code: string;
	readonly status: number;
	readonly requestId: string | null;
	readonly details: unknown;

	constructor(code: string, status: number, requestId: string | null, details: unknown) {
		super(code);
		this.code = code;
		this.status = status;
		this.requestId = requestId;
		this.details = details;
	}
}

const isEnvelope = (value: unknown): value is TErrorEnvelope =>
	typeof value === "object" &&
	value !== null &&
	"error" in value &&
	typeof (value as TErrorEnvelope).error?.code === "string";

export const toApiError = (status: number, body: unknown, headerId: string | null): EApiError =>
	isEnvelope(body)
		? new EApiError(body.error.code, status, body.error.request_id ?? headerId, body.error.details)
		: new EApiError(ERROR_CODE.BAD_RESPONSE, status, headerId, null);

export const networkError = (): EApiError => new EApiError(ERROR_CODE.NETWORK_ERROR, 0, null, null);

export const detailsRecord = (error: EApiError): Record<string, unknown> =>
	typeof error.details === "object" && error.details !== null && !Array.isArray(error.details)
		? (error.details as Record<string, unknown>)
		: {};
