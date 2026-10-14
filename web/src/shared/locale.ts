export const LOCALE = { EN: "en", ID: "id" } as const;
export type TLocale = (typeof LOCALE)[keyof typeof LOCALE];

export const LOCALE_TAG = { en: "en-US", id: "id-ID" } as const satisfies Record<TLocale, string>;

export const STORAGE_KEY = {
	PERSONA: "copilot.persona",
	LOCALE: "copilot.locale",
} as const;

export const DEFAULT_PERSONA = "analis-pusat";
