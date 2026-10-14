export const VIEW = {
	IDLE: "idle",
	LOADING: "loading",
	READY: "ready",
	EMPTY: "empty",
	ERROR: "error",
} as const;

export type TView = (typeof VIEW)[keyof typeof VIEW];
