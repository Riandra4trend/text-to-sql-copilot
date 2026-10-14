import type { TCheckResult } from "../shared/types/answer";
import type { VIEW } from "../shared/view";
import type { EApiError } from "./api-error";

export type TCheck =
	| { view: typeof VIEW.IDLE }
	| { view: typeof VIEW.READY; result: TCheckResult }
	| { view: typeof VIEW.ERROR; error: EApiError };
