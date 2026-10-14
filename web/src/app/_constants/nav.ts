import { ROUTE, type TRoute } from "../../shared/routes";

export const NAV_ICON = {
	WORKSPACE: "workspace",
	MODEL: "model",
	GUARDRAILS: "guardrails",
	EVALUATION: "evaluation",
} as const;
export type TNavIcon = (typeof NAV_ICON)[keyof typeof NAV_ICON];

export const NAV_LABEL_KEY = {
	WORKSPACE: "NAV_WORKSPACE",
	MODEL: "NAV_MODEL",
	GUARDRAILS: "NAV_GUARDRAILS",
	EVALUATION: "NAV_EVALUATION",
} as const;
export type TNavLabelKey = (typeof NAV_LABEL_KEY)[keyof typeof NAV_LABEL_KEY];

export type TNavItem = { route: TRoute; label: TNavLabelKey; icon: TNavIcon };

export const NAV_ITEMS: ReadonlyArray<TNavItem> = [
	{ route: ROUTE.WORKSPACE, label: NAV_LABEL_KEY.WORKSPACE, icon: NAV_ICON.WORKSPACE },
	{ route: ROUTE.MODEL, label: NAV_LABEL_KEY.MODEL, icon: NAV_ICON.MODEL },
	{ route: ROUTE.GUARDRAILS, label: NAV_LABEL_KEY.GUARDRAILS, icon: NAV_ICON.GUARDRAILS },
	{ route: ROUTE.EVALUATION, label: NAV_LABEL_KEY.EVALUATION, icon: NAV_ICON.EVALUATION },
];
