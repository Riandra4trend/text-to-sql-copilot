export const TONE = {
	NEUTRAL: "neutral",
	ACCENT: "accent",
	GUARDRAIL: "guardrail",
	ERROR: "error",
	PASS: "pass",
} as const;

export type TTone = (typeof TONE)[keyof typeof TONE];
