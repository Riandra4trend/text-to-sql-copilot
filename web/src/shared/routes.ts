export const ROUTE = {
	WORKSPACE: "/",
	MODEL: "/model",
	GUARDRAILS: "/guardrails",
	EVALUATION: "/evaluation",
	ANY: "*",
} as const;

export type TRoute = (typeof ROUTE)[keyof typeof ROUTE];
