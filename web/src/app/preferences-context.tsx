import { createContext, type FC, type ReactElement, type ReactNode, useMemo } from "react";
import { DEFAULT_PERSONA, LOCALE, STORAGE_KEY, type TLocale } from "../shared/locale";
import { useStoredState } from "./_hooks/use-stored-state";

export type TPreferences = {
	persona: string;
	setPersona: (persona: string) => void;
	locale: TLocale;
	setLocale: (locale: TLocale) => void;
};

export const PreferencesContext = createContext<TPreferences>({
	persona: DEFAULT_PERSONA,
	setPersona: (): void => undefined,
	locale: LOCALE.EN,
	setLocale: (): void => undefined,
});

type TPreferencesProviderProps = { children: ReactNode };

const asLocale = (value: string): TLocale => (value === LOCALE.ID ? LOCALE.ID : LOCALE.EN);

export const PreferencesProvider: FC<TPreferencesProviderProps> = (props): ReactElement => {
	const [persona, setPersona] = useStoredState(STORAGE_KEY.PERSONA, DEFAULT_PERSONA);
	const [locale, setLocale] = useStoredState(STORAGE_KEY.LOCALE, LOCALE.EN);
	const value = useMemo(
		(): TPreferences => ({ persona, setPersona, locale: asLocale(locale), setLocale }),
		[persona, setPersona, locale, setLocale],
	);
	return <PreferencesContext.Provider value={value}>{props.children}</PreferencesContext.Provider>;
};
