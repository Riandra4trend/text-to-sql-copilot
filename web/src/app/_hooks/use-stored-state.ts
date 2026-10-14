import { useCallback, useState } from "react";
import { LOG_EVENT, logger } from "../../lib/logger";

const read = (key: string, fallback: string): string => {
	try {
		return window.localStorage.getItem(key) ?? fallback;
	} catch {
		logger.warn(LOG_EVENT.STORAGE_UNAVAILABLE, { key });
		return fallback;
	}
};

export const useStoredState = (key: string, fallback: string): [string, (value: string) => void] => {
	const [value, setValue] = useState<string>((): string => read(key, fallback));
	const update = useCallback(
		(next: string): void => {
			setValue(next);
			try {
				window.localStorage.setItem(key, next);
			} catch {
				logger.warn(LOG_EVENT.STORAGE_UNAVAILABLE, { key });
			}
		},
		[key],
	);
	return [value, update];
};
