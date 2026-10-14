import { useContext } from "react";
import type { TLocale } from "../../shared/locale";
import { PreferencesContext, type TPreferences } from "../preferences-context";

export const usePreferences = (): TPreferences => useContext(PreferencesContext);

export const useCopy = <T>(messages: Record<TLocale, T>): T => messages[usePreferences().locale];
